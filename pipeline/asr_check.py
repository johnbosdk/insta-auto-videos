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
# voicing and vowel-length mix-ups that speech recognition makes all the time (रात / राद, गवर / ग़ौर)
FOLD.update(str.maketrans({"द": "त", "ग": "क", "ड": "ट", "ब": "प", "ज": "च", "य": "इ", "-": "",
                           "ि": "इ", "ी": "इ", "ु": "उ", "ू": "उ", "े": "ए", "ै": "ए", "ॅ": "ए",
                           "ो": "उ", "ौ": "उ", "ॉ": "उ", "ा": "ा", "आ": "ा"}))
END_VOWELS = ("ा", "इ", "उ", "ए")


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
    # speech recognition often writes the flap ड़ / ढ़ as र (उड़ → "उर"); treat them as the same sound
    w = unicodedata.normalize("NFD", w.lower()).replace("\u0921\u093C", "र").replace("\u0922\u093C", "र")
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


_UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
          "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
_ORD = ["zeroth", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth",
        "eleventh", "twelfth", "thirteenth", "fourteenth", "fifteenth", "sixteenth", "seventeenth", "eighteenth",
        "nineteenth", "twentieth"]
NUMS = {w: str(i) for i, w in enumerate(_UNITS)} | {w: str(i) for i, w in enumerate(_ORD)}
NUMS.update({"thirty": "30", "forty": "40", "fifty": "50", "hundred": "100", "thousand": "1000",
             "एक": "1", "दो": "2", "तीन": "3", "चार": "4", "पाँच": "5", "पांच": "5", "छह": "6", "सात": "7",
             "आठ": "8", "नौ": "9", "दस": "10", "सौ": "100", "हज़ार": "1000", "हजार": "1000"})
ORDINAL = re.compile(r"^(\d+)(st|nd|rd|th)$")


def _num(w):
    """'three', 'तीन', '3' and '3rd' all become '3' (the recogniser writes numbers either way)."""
    w = ORDINAL.sub(r"\1", w.lower())
    return NUMS.get(w, w)


EN_NUMBER = re.compile(r"\b(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|"
                       r"fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|"
                       r"seventy|eighty|ninety|hundred|thousand|minutes?)\b|"
                       r"ट्वेंटी|थर्टी|फोर्टी|फ़ोर्टी|फिफ्टी|फ़िफ़्टी|सिक्सटी|सेवेंटी|नाइंटी|हंड्रेड|थाउजेंड|थाउज़ेंड|"
                       r"इलेवन|ट्वेल्व|थर्टीन|फिफ्टीन|फाइव|फ़ाइव|नाइन|थ्री|सिक्स", re.I)


def english_numbers(heard):
    """Numbers the voice said in English inside a Hindi line ('twenty seven', 'ट्वेंटी सेवन')."""
    return sorted({m.group(0) for m in EN_NUMBER.finditer(heard)})


def unclear(expected, heard, spoken=None, lang=None):
    """Expected words (caption spelling) that don't clearly come back, compared in order."""
    from tts import english_for, hindi_for
    if lang in ("hi", "hinglish"):
        import hindi_numbers                 # 27 / सत्ताईस / "twenty seven": only the Hindi words match
        expected, heard = hindi_numbers.spell(expected, lang), hindi_numbers.spell(heard, lang)
    exp = _words(expected)
    got = [fold(_num(g)) for g in _words(heard)]
    alts = []
    for w in exp:
        e = english_for(w) if re.search("[\u0900-\u097F]", w) else hindi_for(w)
        alts.append({fold(w), fold(_num(w))} | ({fold(e), fold(_num(e))} if e else set()))
    sm = difflib.SequenceMatcher(None, [min(a) for a in alts], got, autojunk=False)
    flagged = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        lo, hi = max(0, j1 - 1), min(len(got), j2 + 1)
        span = got[lo:hi]
        cands = span + ["".join(span[k:k + 2]) for k in range(len(span) - 1)]   # words split or merged by ASR
        for i in range(i1, i2):
            base = min(alts[i], key=len)
            if len(base) <= 1:
                continue
            best = max((difflib.SequenceMatcher(None, a, c).ratio() for a in alts[i] for c in cands), default=0)
            extra_vowel = any(c == a + v for a in alts[i] for c in span for v in END_VOWELS) and \
                not any(c in alts[i] for c in span)                         # उड़ → "उड़ा": the voice added a vowel
            if extra_vowel or best < (0.75 if len(base) <= 2 else 0.6):
                flagged.append(exp[i])
    return flagged


def check(clips, scenes, lang, spoken=None, sr=24000):
    if load_model() is None:
        return None
    report = []
    for i, (clip, sc) in enumerate(zip(clips, scenes)):
        heard = transcribe(clip, lang, sr)
        sp = spoken[i] if spoken and i < len(spoken) else None
        flagged = unclear(sc["say"], heard, sp, lang)
        if lang in ("hi", "hinglish"):
            flagged += [f"{w} (English number)" for w in english_numbers(heard)]
            import hindi_numbers
            n = max(1, len(_words(hindi_numbers.spell(sc["say"], lang))))
        else:
            n = max(1, len(_words(sc["say"])))
        score = 1 - len(flagged) / n
        report.append({"scene": i, "expected": sc["say"], "voice_text": sp, "heard": heard,
                       "unclear_words": flagged, "match": round(score, 2)})
        print(f"[listen-back] scene {i}: match {score:.0%}" + (f", unclear: {' '.join(flagged)}" if flagged else ""))
        print(f"   voice got: {sp}")
        print(f"   heard:     {heard}")
    return report
