"""Listen back: transcribe each scene's narration and flag words that didn't come out right.

Uses the open-source Whisper model (faster-whisper, MIT licence) on the CPU. It's a safety net,
not a perfect judge: recognition can miss subtle accents, but clearly wrong or missing words show up.
"""
import difflib
import re

import numpy as np

_model = None
PUNCT = re.compile(r"[।॥.,!?;:\"'()\[\]…\-–—]")


def _words(text):
    from tts import strip_tags
    return [w for w in PUNCT.sub(" ", strip_tags(text)).lower().split() if w]


def check(clips, scenes, lang, sr=24000):
    global _model
    from faster_whisper import WhisperModel
    if _model is None:
        _model = WhisperModel("small", device="cpu", compute_type="int8")
    code = {"hi": "hi", "hinglish": "hi", "en": "en"}.get(lang, None)
    report = []
    for i, (clip, sc) in enumerate(zip(clips, scenes)):
        audio = np.asarray(clip, dtype=np.float32)
        if sr != 16000:
            n = int(len(audio) * 16000 / sr)
            audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)
        segs, _ = _model.transcribe(audio, language=code, beam_size=5, vad_filter=False)
        heard = " ".join(s.text.strip() for s in segs)
        exp, got = _words(sc["say"]), _words(heard)
        flagged = []
        for w in exp:
            best = max((difflib.SequenceMatcher(None, w, g).ratio() for g in got), default=0)
            if best < 0.55 and len(w) > 1:
                flagged.append(w)
        score = 1 - len(flagged) / max(1, len(exp))
        report.append({"scene": i, "expected": sc["say"], "heard": heard, "unclear_words": flagged,
                       "match": round(score, 2)})
        print(f"[listen-back] scene {i}: match {score:.0%}" + (f", unclear: {' '.join(flagged)}" if flagged else ""))
        print(f"   heard: {heard}")
    return report
