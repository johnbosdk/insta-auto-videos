"""Listen back: transcribe each scene's narration and flag words that didn't come out right.

Uses the open-source Whisper model (faster-whisper, MIT licence; large-v3-turbo, falling back to small) on the CPU.
It's a safety net, not a perfect judge: speech recognition spells Hindi loosely (it often drops aspiration or
nukta), so the comparison ignores those differences and only flags words that are clearly missing or wrong.
"""
import difflib
import os
import re
import unicodedata

import numpy as np

_model = None
PUNCT = re.compile(r"[।॥.,!?;:\"'()\[\]…\-–—]")
# letters speech recognition commonly swaps in Hindi; mapped together so they don't count as errors
FOLD = str.maketrans({
    "ख": "क", "घ": "ग", "छ": "च", "झ": "ज", "ठ": "ट", "ढ": "ड", "थ": "त", "ध": "द", "फ": "प", "भ": "ब",
    "ष": "स", "श": "स", "ण": "न", "ी": "ि", "ू": "ु", "ै": "े", "ौ": "ो", "ॉ": "ो", "ॅ": "े", "व": "ब", "ओ": "उ", "ई": "इ",
    "ऊ": "उ", "ऐ": "ए", "औ": "उ", "आ": "अ", "ा": "", "ं": "", "ँ": "", "्": "", "़": "", "ृ": "र",
})


def load_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        for name in [os.environ.get("ASR_MODEL", "large-v3-turbo"), "small"]:
            try:
                _model = WhisperModel(name, device="cpu", compute_type="int8")
                print(f"[listen-back] model {name}")
                break
            except Exception as e:  # noqa: BLE001
                print(f"[listen-back] model {name} unavailable: {e}")
    return _model


def fold(w):
    w = unicodedata.normalize("NFD", w.lower())
    return w.translate(FOLD)


def _words(text):
    from tts import strip_tags
    return [w for w in PUNCT.sub(" ", strip_tags(text)).split() if w]


def to16k(clip, sr=24000):
    audio = np.asarray(clip, dtype=np.float32)
    if sr == 16000:
        return audio
    n = int(len(audio) * 16000 / sr)
    return np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)


def transcribe(clip, lang, sr=24000):
    m = load_model()
    code = {"hi": "hi", "hinglish": "hi", "en": "en"}.get(lang, lang)
    segs, _ = m.transcribe(to16k(clip, sr), language=code, beam_size=5, vad_filter=False,
                           condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segs)


def unclear(expected, heard, spoken=None):
    """Expected words (caption spelling) that don't clearly appear in what was heard."""
    from tts import english_for
    got = [fold(g) for g in _words(heard)]
    spoken_words = {w.lower() for w in _words(spoken or "")}
    flagged = []
    for w in _words(expected):
        alts = {fold(w)}
        e = english_for(w) if re.search("[ऀ-ॿ]", w) else None
        if e:
            alts.add(fold(e))
        if len(fold(w)) <= 1:
            continue
        best = max((difflib.SequenceMatcher(None, a, g).ratio() for a in alts for g in got), default=0)
        if best < (0.5 if len(fold(w)) <= 2 else 0.6):
            flagged.append(w)
    return flagged


def check(clips, scenes, lang, spoken=None, sr=24000):
    if load_model() is None:
        return None
    report = []
    for i, (clip, sc) in enumerate(zip(clips, scenes)):
        heard = transcribe(clip, lang, sr)
        sp = spoken[i] if spoken and i < len(spoken) else None
        flagged = unclear(sc["say"], heard, sp)
        n = max(1, len(_words(sc["say"])))
        score = 1 - len(flagged) / n
        report.append({"scene": i, "expected": sc["say"], "voice_text": sp, "heard": heard,
                       "unclear_words": flagged, "match": round(score, 2)})
        print(f"[listen-back] scene {i}: match {score:.0%}" + (f", unclear: {' '.join(flagged)}" if flagged else ""))
        print(f"   voice got: {sp}")
        print(f"   heard:     {heard}")
    return report
