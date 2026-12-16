"""Chatterbox voices (Resemble AI, MIT licence), free and run on the computer itself (no account).

Three versions, all tested in the voice lab (pipeline/voice_lab.py):
  chatterbox      Chatterbox Multilingual v3 (Hindi and English)
  chatterbox_hi   the Hindi-only text model with the standard sound model
  chatterbox_hi3  the Hindi-only text model with its v3 sound model
Needs: pip install chatterbox-tts (with a CPU torch build). About 10-18x slower than real time on
GitHub's free computers, so a 40-second video takes roughly 7-12 minutes.
"""
import inspect
import re
import shutil
from pathlib import Path

import numpy as np

SR = 24000
_models = {}


def available():
    try:
        import chatterbox.mtl_tts  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


def _model(kind):
    if kind in _models:
        return _models[kind]
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    if kind == "mtl":
        sig = inspect.signature(ChatterboxMultilingualTTS.from_pretrained)
        kw = {"t3_model": "v3"} if "t3_model" in sig.parameters else {}
        _models[kind] = ChatterboxMultilingualTTS.from_pretrained(device="cpu", **kw)
        return _models[kind]
    # the Hindi pack ships a Hindi-tuned text model: put it in place of the multilingual one
    from huggingface_hub import snapshot_download
    import torch
    src = inspect.getsource(ChatterboxMultilingualTTS.from_local)
    base = Path(snapshot_download("ResembleAI/chatterbox"))
    hi = Path(snapshot_download("ResembleAI/Chatterbox-Multilingual-hi"))
    d = Path(f"/tmp/chatterbox-{kind}")
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for p in base.iterdir():                          # real copies: the download cache holds read-only links
        if p.is_file():
            shutil.copyfile(p.resolve(), d / p.name)

    def put(src_file, name):
        (d / name).unlink(missing_ok=True)
        shutil.copyfile(src_file.resolve(), d / name)
    for name in re.findall(r"(t3[\w.-]*\.safetensors)", src) or ["t3_mtl23ls_v2.safetensors"]:
        put(hi / "t3_hi.safetensors", name)
    if kind == "hi3" and (hi / "s3gen_v3.pt").exists():
        put(hi / "s3gen_v3.pt", "s3gen.pt")
    put(hi / "grapheme_mtl_merged_expanded_v1.json", "grapheme_mtl_merged_expanded_v1.json")
    orig = torch.nn.Module.load_state_dict

    def lenient(self, state_dict, strict=True, *a, **k):  # v3 files leave out two computed buffers
        return orig(self, state_dict, False, *a, **k)
    torch.nn.Module.load_state_dict = lenient
    try:
        _models[kind] = ChatterboxMultilingualTTS.from_local(d, device="cpu")
    finally:
        torch.nn.Module.load_state_dict = orig
    return _models[kind]


def speak(text, lang, engine="chatterbox"):
    """float32 mono audio at 24 kHz. engine: chatterbox | chatterbox_hi | chatterbox_hi3."""
    kind = {"chatterbox": "mtl", "chatterbox_hi": "hi", "chatterbox_hi3": "hi3"}[engine]
    if lang == "en":
        kind = "mtl"                                  # the Hindi pack only speaks Hindi
    m = _model(kind)
    sig = inspect.signature(m.generate).parameters
    kw = {"language_id": "en" if lang == "en" else "hi"} if "language_id" in sig else {}
    wav = m.generate(text, **kw).squeeze().cpu().numpy().astype(np.float32)
    if m.sr != SR:
        n = int(len(wav) * SR / m.sr)
        wav = np.interp(np.linspace(0, len(wav) - 1, n), np.arange(len(wav)), wav).astype(np.float32)
    return wav
