"""Offline tests using invented data and stand-ins for the GPU libraries."""
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from scripts import download_tabmwp as data
from scripts import smoke_tablegpt as smoke


class DownloadTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        # Git blob ID of the string "hello\n".
        blobs = patch.object(data, "BLOBS", {"sample": "ce013625030ba8dba906f756967f9e9ca394464a"})
        blobs.start()
        self.addCleanup(blobs.stop)

    def test_skip_verified_and_preserve_corrupt_files(self):
        with patch.object(data, "urlopen", return_value=io.BytesIO(b"hello\n")) as fetch:
            data.prepare(self.directory)
            data.prepare(self.directory)
            path = self.directory / "sample"
            path.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                data.prepare(self.directory)
            self.assertEqual(path.read_bytes(), b"changed")
            fetch.assert_called_once()

    def test_corrupt_download_never_published(self):
        with patch.object(data, "urlopen", return_value=io.BytesIO(b"truncated")):
            with self.assertRaises(ValueError):
                data.prepare(self.directory)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_shared_copy_never_written(self):
        with patch.object(data, "urlopen") as fetch:
            with self.assertRaises(FileNotFoundError):
                data.prepare(self.directory, check_only=True)
            fetch.assert_not_called()

    def test_team_files_are_group_readable_and_public_tree_is_protected(self):
        public = self.directory / "public"
        public.mkdir()
        with patch.dict(os.environ, HF_PUBLIC=str(public)):
            with self.assertRaises(ValueError):
                data.prepare(public, share=True)
            self.assertFalse((public / "tabmwp").exists())
            with patch.object(data, "urlopen", return_value=io.BytesIO(b"hello\n")):
                data.prepare(self.directory, share=True)
            target = self.directory / "tabmwp" / "sample"
            self.assertEqual(target.stat().st_mode & 0o777, 0o640)
            data.prepare(target.parent, check_only=True)


class SmokeTests(unittest.TestCase):
    def test_gateway_prefers_public_and_skips_partial_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            public = root / "models" / smoke.MODEL_ID
            cache = root / "hub" / "models--tablegpt--TableGPT2-7B"
            revision = "a" * 40
            snapshot = cache / "snapshots" / revision
            (cache / "refs").mkdir(parents=True)
            (cache / "refs" / "main").write_text(revision)

            def locate():
                return subprocess.run(
                    ["bash", "cluster/check.sh"], capture_output=True, text=True,
                    env={"HOME": tmp, "HF_PUBLIC": tmp, "HF_HUB_CACHE": str(root / "hub")},
                )

            self.assertNotEqual(locate().returncode, 0)
            for folder in (snapshot, public):
                folder.mkdir(parents=True)
                for name in ("config.json", "tokenizer.json", "tokenizer_config.json",
                             "model.safetensors.index.json"):
                    (folder / name).write_text("{}")
                for i in range(1, 5):
                    (folder / f"model-{i:05d}-of-00004.safetensors").write_bytes(b"mock")
                selected = locate()
                self.assertEqual(selected.returncode, 0, selected.stderr)
                self.assertEqual(selected.stdout.strip(), str(folder))
                with patch.dict(os.environ, PROJECT4_MODEL_DIR=selected.stdout.strip()):
                    self.assertEqual(smoke.model_directory(), folder)
            (public / "tokenizer.json").unlink()
            self.assertEqual(locate().stdout.strip(), str(snapshot))
            (snapshot / "model-00003-of-00004.safetensors").unlink()
            self.assertNotEqual(locate().returncode, 0)

    def test_complete_table_and_choices_without_labels(self):
        problem = dict(table_title="Sales", table="A | 1\nB | 2", question="Sum?",
                       choices=["three", "four"], unit="EUR", answer="GOLD", solution="SECRET")
        prompt = smoke.build_prompt(problem)
        for value in ("Sales", "A | 1\nB | 2", "Sum?", "three", "four", "EUR"):
            self.assertIn(value, prompt)
        for value in ("GOLD", "SECRET"):
            self.assertNotIn(value, prompt)

    def test_only_dev_is_required(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, HF_PUBLIC=tmp, PROJECT4_MODEL_DIR=""):
            root = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                smoke.model_directory()
            folder = root / "models" / smoke.MODEL_ID
            folder.mkdir(parents=True)
            (folder / "config.json").touch()
            (root / "problems_dev.json").write_text('{"7":{"table":"A","question":"Q"}}')
            with patch.object(smoke, "generate", return_value="example") as generate:
                smoke.main(root)
            generate.assert_called_once_with(smoke.build_prompt({"table": "A", "question": "Q"}), folder)

    def test_offline_generation_and_precision(self):
        for bf16 in (True, False):
            torch, hf = MagicMock(), MagicMock()
            torch.__version__ = "mock"
            torch.cuda.is_bf16_supported.return_value = bf16
            tokenizer = hf.AutoTokenizer.from_pretrained.return_value
            tokenizer.decode.return_value = " answer "
            tokens = {"input_ids": MagicMock(shape=(1, 25))}
            tokenizer.apply_chat_template.return_value.to.return_value = tokens
            model = hf.AutoModelForCausalLM.from_pretrained.return_value
            with patch.dict(sys.modules, torch=torch, transformers=hf):
                self.assertEqual(smoke.generate("example", Path("shared")), "answer")
            dtype = torch.bfloat16 if bf16 else torch.float16
            hf.BitsAndBytesConfig.assert_called_once_with(load_in_4bit=True, bnb_4bit_compute_dtype=dtype)
            for loader in (hf.AutoTokenizer, hf.AutoModelForCausalLM):
                self.assertTrue(loader.from_pretrained.call_args.kwargs["local_files_only"])
            self.assertIs(hf.AutoModelForCausalLM.from_pretrained.call_args.kwargs["dtype"], dtype)
            model.generate.return_value.__getitem__.assert_called_once_with((0, slice(25, None)))
