#!/usr/bin/env python3
"""Free voice lab: the same Hinglish lines in several voices, so a person can pick one by ear.

Voices: today's paid voice (Polly Arjun) and free voice (Kokoro) as references, then free open-source
candidates (Chatterbox Multilingual, MIT licence). For each: time taken on this computer, how well the
listen-back check hears it, and a numbered clip in out/voice-lab.mp4. Results: out/voice-lab.json.
Run on GitHub with the "Free voice lab" workflow.
"""
import inspect
import json
import re
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tts  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
SR = 24000
FONT = ROOT / "assets" / "fonts" / "Poppins-Bold.ttf"
LINES = [
    "इतने घने कोहरे में, जब रनवे दिखता ही नहीं… पायलट प्लेन को लैंड कैसे करता है?",
    "ठंड में फ़ोन की बैटरी बची होने पर भी, फ़ोन अचानक बंद क्यों हो जाता है? जवाब छुपा है बैटरी के अंदर।",
]
HINGLISH = {"voice": "hm_omega", "kokoro_lang": "hi", "speed": 1.08}


def resample(audio, sr):
    audio = np.asarray(audio, dtype=np.float32).reshape(-1)
    if sr == SR:
        return audio
    n = int(len(audio) * SR / sr)
    return np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)


# ------------------------------------------------------------------ voices
def polly(text):
    vc = tts.voice_config()
    return tts.polly_tts(tts.voice_text(text, "hinglish", "polly"), "hinglish", vc), SR


def kokoro(text):
    return tts.kokoro_tts(tts.voice_text(tts.strip_tags(text), "hinglish", "kokoro"), HINGLISH), SR


_cb = {}


def chatterbox_model(kind):
    if kind in _cb:
        return _cb[kind]
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    if kind == "mtl":
        sig = inspect.signature(ChatterboxMultilingualTTS.from_pretrained)
        kw = {"t3_model": "v3"} if "t3_model" in sig.parameters else {}
        _cb[kind] = ChatterboxMultilingualTTS.from_pretrained(device="cpu", **kw)
    else:  # the Hindi-only pack: same model files, Hindi-tuned text model ("hi" keeps the old vocoder, "hi3" uses v3)
        from huggingface_hub import snapshot_download
        src = inspect.getsource(ChatterboxMultilingualTTS.from_local)
        print("from_local expects:", sorted(set(re.findall(r"[\w.-]+\.(?:safetensors|pt|json)", src))))
        base = Path(snapshot_download("ResembleAI/chatterbox"))
        hi = Path(snapshot_download("ResembleAI/Chatterbox-Multilingual-hi"))
        print("hindi pack files:", sorted(p.name for p in hi.iterdir()))
        d = Path("/tmp/cb-hi")
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        for p in base.iterdir():                     # real copies (the cache holds read-only links)
            if p.is_file():
                shutil.copyfile(p.resolve(), d / p.name)

        def put(src_file, name):
            (d / name).unlink(missing_ok=True)
            shutil.copyfile(src_file.resolve(), d / name)
        t3_names = re.findall(r"(t3[\w.-]*\.safetensors)", src) or ["t3_mtl23ls_v2.safetensors"]
        for name in t3_names:
            put(hi / "t3_hi.safetensors", name)
        if kind == "hi3" and (hi / "s3gen_v3.pt").exists():
            put(hi / "s3gen_v3.pt", "s3gen.pt")
        put(hi / "grapheme_mtl_merged_expanded_v1.json", "grapheme_mtl_merged_expanded_v1.json")
        import torch
        orig = torch.nn.Module.load_state_dict

        def lenient(self, state_dict, strict=True, *a, **k):   # v3 files leave out two computed buffers
            return orig(self, state_dict, False, *a, **k)
        torch.nn.Module.load_state_dict = lenient
        try:
            _cb[kind] = ChatterboxMultilingualTTS.from_local(d, device="cpu")
        finally:
            torch.nn.Module.load_state_dict = orig
    return _cb[kind]


def chatterbox(text, kind="mtl", **opts):
    m = chatterbox_model(kind)
    sig = inspect.signature(m.generate).parameters
    kw = {k: v for k, v in opts.items() if k in sig}
    if "language_id" in sig:
        kw["language_id"] = "hi"
    wav = m.generate(tts.strip_tags(text), **kw)
    return wav.squeeze().cpu().numpy(), m.sr


CANDIDATES = [
    ("Today's paid voice: Amazon Polly Arjun", polly),
    ("Today's free voice: Kokoro", kokoro),
    ("Chatterbox Multilingual (free, MIT)", lambda t: chatterbox(t)),
    ("Chatterbox Hindi pack (free, MIT)", lambda t: chatterbox(t, kind="hi")),
    ("Chatterbox Hindi pack, v3 sound (free, MIT)", lambda t: chatterbox(t, kind="hi3")),
]


# ------------------------------------------------------------------ the numbered clip
def card(n, wav_path, out_path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x0f172a:s=720x1280:r=25",
                    "-i", str(wav_path), "-vf",
                    f"drawtext=fontfile={FONT}:text='Voice {n}':fontcolor=white:fontsize=120:"
                    "x=(w-text_w)/2:y=(h-text_h)/2",
                    "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100",
                    str(out_path)], check=True)


def main():
    OUT.mkdir(exist_ok=True)
    from asr_check import transcribe, unclear
    results, parts = [], []
    for n, (label, fn) in enumerate(CANDIDATES, 1):
        row = {"n": n, "voice": label}
        try:
            t0 = time.time()
            clips = []
            for line in LINES:
                audio, sr = fn(line)
                clips.append(resample(audio, sr))
            secs = time.time() - t0
            gap = np.zeros(int(0.7 * SR), np.float32)
            audio = np.concatenate([np.zeros(int(0.8 * SR), np.float32)] + [x for c in clips for x in (c, gap)])
            audio = audio / (np.max(np.abs(audio)) or 1) * 0.9
            spoken = sum(len(c) for c in clips) / SR
            heard = [transcribe(c, "hinglish") for c in clips]
            miss = [w for line, h in zip(LINES, heard) for w in (unclear(line, h) or [])]
            words = sum(len(line.split()) for line in LINES)
            row.update(ok=True, make_seconds=round(secs, 1), audio_seconds=round(spoken, 1),
                       speed=f"{secs / spoken:.1f}x real time", heard=heard, unclear=miss,
                       match=f"{100 * (1 - len(miss) / words):.0f}%")
            wav = OUT / f"voice-lab-{n}.wav"
            sf.write(wav, audio, SR)
            mp4 = OUT / f"voice-lab-{n}.mp4"
            card(n, wav, mp4)
            parts.append(mp4)
        except Exception as e:  # noqa: BLE001
            row.update(ok=False, error=f"{type(e).__name__}: {str(e)[:300]}")
            traceback.print_exc()
        print(json.dumps(row, ensure_ascii=False))
        results.append(row)
    if parts:
        lst = OUT / "voice-lab-list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                        str(OUT / "voice-lab.mp4")], check=True)
        for p in parts:
            p.unlink()
    (OUT / "voice-lab.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"voice lab: {sum(r['ok'] for r in results)} of {len(results)} voices made")


if __name__ == "__main__":
    main()
