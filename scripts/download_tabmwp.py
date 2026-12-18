"""Fetch the official text splits on the cluster, or verify a shared copy."""
import argparse
import hashlib
import os
from pathlib import Path
from shutil import copyfileobj
from tempfile import NamedTemporaryFile
from urllib.request import urlopen


REVISION = "5a1a52214521590b075f545b76a4f5ce666345e3"
BASE_URL = f"https://raw.githubusercontent.com/lupantech/PromptPG/{REVISION}/data/tabmwp"
# Git blob IDs from the PromptPG tree at REVISION. These identify the exact
# files, including original line endings, without reserializing the JSON.
BLOBS = {
    "problems_train.json": "bebca41ffd8124b196781ecd2ee36488961e0d0a",
    "problems_dev.json": "5506b356bc3e45b0aa8d245dc3f927a67da3f50f",
    "problems_test.json": "eb3a92279b57aa84ce7bb7d3051c7b9749a1aadc",
    "splits.json": "dae553b2006b94b08d59858c0a4f435f192de7db",
}


def verify(path, expected):
    digest = hashlib.sha1(f"blob {path.stat().st_size}\0".encode())
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"{path} does not match PromptPG {REVISION}")


def team_directory(parent):
    """Create a group-readable subdirectory only in a designated team space."""
    parent = parent.resolve(strict=True)
    public = Path(os.environ["HF_PUBLIC"]).resolve(strict=True)
    directory = parent / "tabmwp"
    if directory == public or public in directory.parents or directory.is_symlink():
        raise ValueError("Choose a writable project directory outside HF_PUBLIC.")
    group = parent.stat().st_gid
    if not directory.exists():
        directory.mkdir(mode=0o700)
        if directory.stat().st_gid != group:
            os.chown(directory, -1, group)
        directory.chmod(0o750)
    if directory.stat().st_gid != group or directory.stat().st_mode & 0o050 != 0o050:
        raise PermissionError(f"Check group read and traversal permissions on {directory}")
    return directory


def prepare(directory, check_only=False, share=False):
    if share:
        directory = team_directory(directory)
    elif not check_only:
        directory.mkdir(parents=True, exist_ok=True)
    print(f"Data directory: {directory}")
    for name, expected in BLOBS.items():
        target = directory / name
        if target.exists() or check_only:
            verify(target, expected)
        else:
            # Publish only a verified file. Leave existing files untouched.
            with NamedTemporaryFile(dir=directory) as tmp:
                with urlopen(f"{BASE_URL}/{name}", timeout=60) as source:
                    copyfileobj(source, tmp)
                tmp.flush()
                verify(Path(tmp.name), expected)
                if share:
                    group = directory.stat().st_gid
                    if os.fstat(tmp.fileno()).st_gid != group:
                        os.fchown(tmp.fileno(), -1, group)
                    os.fchmod(tmp.fileno(), 0o640)
                os.link(tmp.name, target)
        if share and (target.stat().st_gid != directory.stat().st_gid or not target.stat().st_mode & 0o040):
            raise PermissionError(f"Check group read access on {target}")
        print(f"Verified {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-only", action="store_true", help="Never write or download")
    mode.add_argument("--share", action="store_true", help="Create tabmwp under the given team directory")
    args = parser.parse_args()
    print(f"PromptPG {REVISION}")
    prepare(args.directory, check_only=args.check_only, share=args.share)
