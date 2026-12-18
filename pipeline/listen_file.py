#!/usr/bin/env python3
"""Careful word-by-word listen of one finished video: every word the recogniser heard, with its time and how
sure it was, lined up against the script. Prints the words that are missing, different, extra, or low-confidence
(the voice probably said them oddly).

    python3 pipeline/listen_file.py video.mp4 script.json
"""
import json
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asr_check  # noqa: E402
import hindi_numbers  # noqa: E402


def words(text):
    return [w for w in re.split(r"[\s\-‑–—,.!?।:;\"'“”‘’()…\[\]<>]+", text) if w]


def main(mp4, script_path):
    script = json.loads(Path(script_path).read_text(encoding="utf-8"))
    lang = script.get("lang", "hi")
    wav = Path("/tmp/listen.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-ac", "1", "-ar", "16000", str(wav)], check=True)
    audio, sr = sf.read(wav, dtype="float32")
    m = asr_check.load_model()
    code = {"hi": "hi", "hinglish": "hi", "en": "en"}.get(lang, lang)
    heard = []                                            # (start, end, word, probability)
    t, step, win = 0.0, 19.0, 20.0
    while t < len(audio) / sr:
        part = audio[int(t * sr):int((t + win) * sr)]
        segs, _ = m.transcribe(part, language=code, beam_size=5, vad_filter=False, word_timestamps=True,
                               condition_on_previous_text=False)
        for s in segs:
            for w in s.words or []:
                if t == 0 or w.start >= 1.0:
                    heard.append((w.start + t, w.end + t, w.word.strip(), w.probability))
        t += step
    expected = " ".join(hindi_numbers.spell(sc["say"], lang) for sc in script["scenes"])
    exp = words(re.sub(r"\[[^\]]*\]|<[^>]+>", " ", expected))
    got = [h[2] for h in heard]
    fe = [asr_check.fold(w) for w in exp]
    fg = [asr_check.fold(re.sub(r"[^\w\u0900-\u097F]", "", w)) for w in got]
    sm = SequenceMatcher(a=fe, b=fg, autojunk=False)
    print(f"{len(exp)} words in the script, {len(got)} heard\n")
    problems = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        when = f"{heard[j1][0]:5.1f}s" if j1 < len(heard) else "  end"
        if tag == "equal":
            for k in range(j2 - j1):
                s, e, w, p = heard[j1 + k]
                if p < 0.6:
                    problems += 1
                    print(f"{s:5.1f}s  UNSURE ({p:.0%})  heard '{w}'  for '{exp[i1 + k]}'")
            continue
        problems += 1
        print(f"{when}  {tag.upper():7s} script: {' '.join(exp[i1:i2]) or '-'}  |  heard: {' '.join(got[j1:j2]) or '-'}"
              + (f"  (sure {min(h[3] for h in heard[j1:j2]):.0%})" if j2 > j1 else ""))
    print(f"\n{problems} places to listen to")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
