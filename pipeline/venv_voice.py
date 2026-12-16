"""Free voices that run in their own Python environment (see pipeline/voice_worker.py).

  svara_f   Svara-TTS Hindi/Indian-English female (Kenpath, Apache-2.0, built with Llama)
  svara_m   Svara-TTS Hindi/Indian-English male

Picked in the voice lab (pipeline/voice_lab.py): Svara female had the most natural sound of every free
voice tested. The environment is made by the posting workflow; if it is missing, the rotation skips these.
"""
import json
import os
import queue
import subprocess
import tempfile
import threading
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 24000
PYTHONS = {"svara": os.environ.get("SVARA_PYTHON", "/tmp/svara-venv/bin/python")}
ENGINES = {"svara_f": ("svara", {"hi": "Hindi (Female)", "en": "English (Female)"}),
           "svara_m": ("svara", {"hi": "Hindi (Male)", "en": "English (Male)"})}
# Svara speaks slower than the other voices: speed it up a little, keeping the pitch (ffmpeg atempo)
PACE = {"svara": 1.12}
_workers = {}


def _tempo(audio, factor):
    if abs(factor - 1) < 0.01:
        return audio
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                            "-af", f"atempo={factor}", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"],
                           input=np.ascontiguousarray(audio, dtype=np.float32).tobytes(),
                           capture_output=True, check=True, timeout=120)
        return np.frombuffer(r.stdout, dtype=np.float32).copy()
    except Exception as e:  # noqa: BLE001
        print(f"{factor}x speed-up skipped: {e}")
        return audio


def available(engine):
    fam = ENGINES[engine][0]
    return Path(PYTHONS[fam]).exists()


def _worker(fam):
    w = _workers.get(fam)
    if w and w[0].poll() is None:
        return w
    p = subprocess.Popen([PYTHONS[fam], str(Path(__file__).with_name("voice_worker.py"))],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    answers = queue.Queue()

    def read():
        for line in p.stdout:
            answers.put(line)
        answers.put(None)
    threading.Thread(target=read, daemon=True).start()
    _workers[fam] = (p, answers)
    return _workers[fam]


def speak(text, lang, engine, timeout=900):
    """float32 mono audio at 24 kHz. The first call also loads the model (about 10 s, or a minute to download)."""
    fam, speakers = ENGINES[engine]
    p, answers = _worker(fam)
    fd, out = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        p.stdin.write(json.dumps({"engine": fam, "speaker": speakers["en" if lang == "en" else "hi"],
                                  "text": text, "out": out}, ensure_ascii=False) + "\n")
        p.stdin.flush()
        try:
            line = answers.get(timeout=timeout)
        except queue.Empty:
            p.kill()
            raise RuntimeError(f"{engine} took longer than {timeout} s for one line")
        if line is None:
            raise RuntimeError(f"{engine} voice process stopped")
        ans = json.loads(line)
        if not ans.get("ok"):
            raise RuntimeError(ans.get("error", "unknown error"))
        audio, sr = sf.read(out, dtype="float32")
    finally:
        Path(out).unlink(missing_ok=True)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if sr != SR:
        n = int(len(audio) * SR / sr)
        audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)
    return _tempo(audio.astype(np.float32), PACE.get(fam, 1.0))
