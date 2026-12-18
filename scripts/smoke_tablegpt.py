"""Generate a single zero-shot TabMWP dev answer using an offline TableGPT2 copy."""
import argparse
import json
import os
from pathlib import Path


MODEL_ID = "tablegpt/TableGPT2-7B"
MAX_NEW_TOKENS = 128


def build_prompt(problem):
    # Explicit allowlist. Do not send the answer, solution or question type.
    parts = ["Answer the question using the table. Give only the final answer."]
    if problem.get("table_title"):
        parts.append(problem["table_title"])
    parts.extend([problem["table"], problem["question"]])
    if problem.get("unit"):
        parts.append(f"Unit: {problem['unit']}")
    if problem.get("choices"):
        parts.append("Options: " + " | ".join(map(str, problem["choices"])))
    return "\n\n".join(parts)


def model_directory():
    if os.environ.get("PROJECT4_MODEL_DIR"):
        folder = Path(os.environ["PROJECT4_MODEL_DIR"])
    elif os.environ.get("HF_PUBLIC"):
        folder = Path(os.environ["HF_PUBLIC"]) / "models" / MODEL_ID
    else:
        raise RuntimeError("No offline TableGPT2 model configured.")
    if not (folder / "config.json").is_file():
        raise FileNotFoundError(f"Missing model at {folder}. Ask cluster support.")
    return folder


def generate(prompt, folder):
    # Keep CPU-only tests independent from PyTorch and model downloads.
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    if not torch.cuda.is_available():
        raise RuntimeError("Submit a Slurm job with one GPU.")
    # A CUDA build can detect an older GPU without supporting its kernels.
    print("CUDA test:", (torch.ones(1, device="cuda:0") + 1).item())
    native_bf16 = torch.cuda.is_bf16_supported(including_emulation=False)
    dtype = torch.bfloat16 if native_bf16 else torch.float16
    print(f"GPU: {torch.cuda.get_device_name(0)}, torch: {torch.__version__}, dtype: {dtype}")
    print(f"Model: {folder}, 4-bit, greedy, max_new_tokens={MAX_NEW_TOKENS}")

    tokenizer = AutoTokenizer.from_pretrained(folder, padding_side="left", local_files_only=True)
    tokenizer.use_default_system_prompt = False
    tokenizer.pad_token_id = tokenizer.eos_token_id
    model = AutoModelForCausalLM.from_pretrained(
        folder,
        local_files_only=True,
        quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=dtype),
        device_map={"": 0},
        dtype=dtype,
    )
    model.eval()
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": prompt},
    ]
    inputs = tokenizer.apply_chat_template(
        messages, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt"
    ).to(model.device)
    with torch.inference_mode():
        output = model.generate(
            **inputs, do_sample=False, max_new_tokens=MAX_NEW_TOKENS,
            pad_token_id=tokenizer.pad_token_id,
        )
    new_tokens = output[0, inputs["input_ids"].shape[1]:]
    answer = tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
    if not answer:
        raise RuntimeError("The model returned an empty answer.")
    return answer


def main(directory):
    folder = model_directory()
    with (directory / "problems_dev.json").open(encoding="utf-8") as source:
        dev = json.load(source)
    # Fixed example in the pinned file. The test split is never used for inference.
    question_id, problem = next(iter(dev.items()))
    print(f"TabMWP dev, question {question_id}, direct prompt v1")
    print("Prediction:", generate(build_prompt(problem), folder))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
