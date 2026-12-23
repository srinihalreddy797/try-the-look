"""Download everything the local AI needs. Safe to stop and run again: it carries on where it stopped.

    python download.py            download what is missing
    python download.py --status   show progress only
"""
import ctypes
import hashlib
import os
import subprocess
import sys
import time
from pathlib import Path

# Same folder server.py uses. Outside the repo, because everything together is about 10 GB.
HERE = Path(os.environ.get("LOCAL_AI_HOME") or Path(__file__).resolve().parents[2] / "local-ai")
HF = "https://huggingface.co/fashn-ai"
TORCH = "https://download.pytorch.org/whl/cu126"
# (where to save, url, size in bytes or None, sha256)  small files first
FILES = [
    ("weights/dwpose/dw-ll_ucoco_384.onnx", f"{HF}/DWPose/resolve/main/dw-ll_ucoco_384.onnx", 134399116,
     "724f4ff2439ed61afb86fb8a1951ec39c6220682803b4a8bd4f598cd913b1843"),
    ("weights/dwpose/yolox_l.onnx", f"{HF}/DWPose/resolve/main/yolox_l.onnx", 216746733,
     "7860ae79de6c89a3c1eb72ae9a2756c0ccfbe04b7791bb5880afabd97855a411"),
    ("weights/human-parser/model.safetensors", f"{HF}/fashn-human-parser/resolve/main/model.safetensors", 256146352,
     "e43c8c8a9b04f28798f0a4630cf18caa2cdb27a0d454fae43a5716e6f7078244"),
    ("weights/human-parser/config.json", f"{HF}/fashn-human-parser/resolve/main/config.json", 1654,
     "87bd5b66419dbfa7c02cfbeb94e292454863b1606c5df29526b19a6c1de70d9f"),
    ("weights/model.safetensors", f"{HF}/fashn-vton-1.5/resolve/main/model.safetensors", 1943668048,
     "d6cd38286885bc29fa487ea9383f80ffeb95862e7747c630d42c5d3c05bdd35a"),
    ("wheels/torchvision-0.22.1+cu126-cp311-cp311-win_amd64.whl",
     f"{TORCH}/torchvision-0.22.1%2Bcu126-cp311-cp311-win_amd64.whl", None,
     "a2f2dec920c2f023e406caf342fae0d9071eeaca54fc0367ef66136765e6de5b"),
    ("wheels/torch-2.7.1+cu126-cp311-cp311-win_amd64.whl",
     f"{TORCH}/torch-2.7.1%2Bcu126-cp311-cp311-win_amd64.whl", 2716982502,
     "f3af23387ac106b5b01dbef0eb021883e0c00ff4073477b7ce1cbade5ef5038d"),
]


def part(path: Path) -> Path:
    return path.with_name(path.name + ".part")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def status() -> None:
    got = 0
    for name, _, size, _ in FILES:
        path = HERE / name
        done = path.exists()
        have = path.stat().st_size if done else part(path).stat().st_size if part(path).exists() else 0
        got += have
        print(f"  {'done' if done else '....'}  {have / 1e6:7.0f} / {size / 1e6 if size else 0:5.0f} MB  {name}")
    print(f"  total {got / 1e9:.2f} GB of about 5.3 GB")


def fetch(name: str, url: str, size: int | None, digest: str) -> None:
    path = HERE / name
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = part(path)
    while True:
        have = tmp.stat().st_size if tmp.exists() else 0
        if not (size and have >= size):
            print(f"{time.strftime('%H:%M')} {name}: from {have / 1e6:.0f} MB", flush=True)
            # Give up on a stalled connection after 60 s; the loop then resumes it.
            code = subprocess.run(["curl", "-sSfL", "-C", "-", "--connect-timeout", "30", "--speed-limit", "1000",
                                   "--speed-time", "60", "-o", str(tmp), url]).returncode
            if code:
                time.sleep(15)
                # Unknown size: a finished file makes the server refuse the resume, so check it below.
                if size or not tmp.exists() or sha256(tmp) != digest:
                    continue
        if sha256(tmp) == digest:
            tmp.rename(path)
            print(f"{time.strftime('%H:%M')} {name}: finished and verified", flush=True)
            return
        print(f"{name}: damaged download, starting this file again", flush=True)
        tmp.unlink()


if __name__ == "__main__":
    if "--status" not in sys.argv:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # stay awake while this runs
        for item in FILES:
            fetch(*item)
    status()
