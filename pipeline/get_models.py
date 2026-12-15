#!/usr/bin/env python3
"""Download the free Kokoro voice model (about 350 MB) if it isn't cached yet."""
import os
import sys
import urllib.request
from pathlib import Path

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro-v1.0.onnx": 300_000_000, "voices-v1.0.bin": 25_000_000}
DEST = Path(os.environ.get("KOKORO_DIR", Path(__file__).resolve().parent.parent / "models"))

DEST.mkdir(parents=True, exist_ok=True)
for name, min_size in FILES.items():
    p = DEST / name
    if p.exists() and p.stat().st_size >= min_size:
        print(f"cached {name}")
        continue
    print(f"downloading {name}")
    urllib.request.urlretrieve(BASE + name, p)
    if p.stat().st_size < min_size:
        sys.exit(f"{name} looks incomplete")
