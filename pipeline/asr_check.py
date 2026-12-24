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


def transcribe(clip, lang, sr=24000, words=False):
    m = load_model()
    code = {"hi": "hi", "hinglish": "hi", "en": "en"}.get(lang, lang)
    segs, _ = m.transcribe(to16k(clip, sr), language=code, beam_size=5, vad_filter=False,
                           condition_on_previous_text=False, word_timestamps=words)
    segs = list(segs)
    text = " ".join(s.text.strip() for s in segs)
    if not words:
        return text
    return text, [(w.start, w.end, w.word) for s in segs for w in (s.words or [])]


def wordless_sound(clip, timings, sr=24000, min_len=0.6):
    """Stretches where the voice makes sound but the recogniser heard no word: babble or another language.
    Returns (spans in the middle, start of babble after the last word or None)."""
    x = to16k(clip, sr)
    hop = 320                                                    # 20 ms at 16 kHz
    n = len(x) // hop
    if n < 5:
        return [], None
    rms = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1))
    voiced = rms > max(0.01, 0.15 * float(np.percentile(rms, 95)))
    covered = np.zeros(n, bool)
    for a, b, _ in timings:
        covered[max(0, int((a - 0.2) * 50)):min(n, int((b + 0.25) * 50) + 1)] = True
    odd = voiced & ~covered
    spans, k = [], 0
    while k < n:                                                 # runs of wordless sound, small gaps bridged
        if odd[k]:
            j = k
            while j < n and (odd[j] or (j + 7 < n and odd[j:j + 8].any())):
                j += 1
            if (j - k) / 50 >= min_len:
                spans.append((round(k / 50, 2), round(j / 50, 2)))
            k = j
        k += 1
    last = max((b for _, b, _ in timings), default=0)
    tail = [sp for sp in spans if sp[0] >= last]
    middle = [sp for sp in spans if sp[0] < last]
    return middle, (round(last + 0.25, 2) if tail else None)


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


LETTERS = {"ए": "a", "बी": "b", "सी": "c", "डी": "d", "ई": "e", "एफ": "f", "एफ़": "f", "जी": "g", "एच": "h", "आई": "i",
           "जे": "j", "के": "k", "एल": "l", "एम": "m", "एन": "n", "ओ": "o", "पी": "p", "क्यू": "q", "आर": "r",
           "एस": "s", "टी": "t", "यू": "u", "वी": "v", "डब्ल्यू": "w", "एक्स": "x", "वाई": "y", "ज़ेड": "z", "जेड": "z"}
_LET = "|".join(sorted(map(re.escape, LETTERS), key=len, reverse=True))
SPELLED = re.compile(rf"(?<![\u0900-\u097F])(?:{_LET})(?:[-‑](?:{_LET}))+(?![\u0900-\u097F])")      # एच-यू-आई-डी
SPACED = re.compile(rf"(?<![\u0900-\u097F])(?:{_LET})(?:[\s-]+(?:{_LET}))+(?![\u0900-\u097F])")   # एच यू आई डी


def acronyms(expected, heard):
    """Letters spelled out in the script (एच-यू-आई-डी) and the same letters heard any way (HUID, H.U.I.D.,
    एच यू आई डी) become one word, 'huid', on both sides."""
    def code(m):
        return "".join(LETTERS[p] for p in re.split(r"[\s\-‑]+", m.group(0)) if p)
    found = {code(m) for m in SPELLED.finditer(expected)}
    if not found:
        return expected, heard
    expected = SPELLED.sub(code, expected)
    heard = SPACED.sub(lambda m: code(m) if code(m) in found else m.group(0), heard)
    heard = re.sub(r"\b(?:[A-Za-z]\.?\s?){2,}\b", lambda m: re.sub(r"[.\s]", "", m.group(0)).lower()
                   if re.sub(r"[.\s]", "", m.group(0)).lower() in found else m.group(0), heard)
    return expected, heard


HI_LETTER = {v: k for k, v in LETTERS.items() if "\u093C" not in k}     # c -> सी


def letter_words(expected, heard):
    """A Hindi word that sounds like letter names (सीटी = 'see-tee') often comes back from the recogniser in
    capitals ('CT'); when the script has that very word, read the capitals back as it."""
    want = set(_words(expected))
    def back(m):
        w = "".join(HI_LETTER.get(c, "?") for c in m.group(0).lower())
        return w if w in want else m.group(0)
    return re.sub(r"\b[A-Z]{2,4}\b", back, heard)


def english_numbers(heard):
    """Numbers the voice said in English inside a Hindi line ('twenty seven', 'ट्वेंटी सेवन')."""
    return sorted({m.group(0) for m in EN_NUMBER.finditer(heard)})


def unclear(expected, heard, spoken=None, lang=None):
    """Expected words (caption spelling) that don't clearly come back, compared in order."""
    from tts import english_for, hindi_for
    if lang in ("hi", "hinglish"):
        import hindi_numbers                 # 27 / सत्ताईस / "twenty seven": only the Hindi words match
        expected, heard = hindi_numbers.spell(expected, lang), hindi_numbers.spell(heard, lang)
        expected, heard = acronyms(expected, heard)
        heard = letter_words(expected, heard)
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
        extra = (j2 - j1) - (i2 - i1)
        if tag == "insert":                             # a heard word the script doesn't have ("15", "अरे"): a slip
            ins = [g for g in got[j1:j2] if len(fold(g)) > 1]
            if ins:
                flagged.append("extra words: " + " ".join(ins[:4]))
        elif extra >= 2:                                # replaced by more words than the script has: babble
            flagged.append("extra words: " + " ".join(got[j1:j2][:4]))
        lo, hi = max(0, j1 - 1), min(len(got), j2 + 1)
        span = got[lo:hi]
        cands = span + ["".join(span[k:k + 2]) for k in range(len(span) - 1)]   # words split or merged by ASR
        for i in range(i1, i2):
            base = min(alts[i], key=len)
            if len(base) <= 1:
                continue
            joined = {a + fold(exp[i + 1]) for a in alts[i]} if i + 1 < len(exp) else set()
            joined |= {fold(exp[i - 1]) + a for a in alts[i]} if i > 0 else set()
            if any(c in joined for c in span):              # two script words written as one ("रास्ताबंद")
                continue
            best = max((difflib.SequenceMatcher(None, a, c).ratio() for a in alts[i] for c in cands), default=0)
            extra_vowel = any(c == a + v for a in alts[i] for c in span for v in END_VOWELS) and \
                not any(c in alts[i] for c in span)                         # उड़ → "उड़ा": the voice added a vowel
            if extra_vowel or best < (0.75 if len(base) <= 2 else 0.6):
                flagged.append(exp[i])
    for k in range(len(got) - 2):                      # "बचा बचा बचा": the same word 3 times in a row
        if got[k] == got[k + 1] == got[k + 2] and len(got[k]) > 1:
            exp_runs = any(fold(exp[t]) == fold(exp[t + 1]) == fold(exp[t + 2]) for t in range(len(exp) - 2))
            if not exp_runs:
                flagged.append(f"repeated: {' '.join(_words(heard)[k:k + 3])}")
                break
    return flagged


def check(clips, scenes, lang, spoken=None, sr=24000):
    if load_model() is None:
        return None
    report = []
    for i, (clip, sc) in enumerate(zip(clips, scenes)):
        heard, timings = transcribe(clip, lang, sr, words=True)
        sp = spoken[i] if spoken and i < len(spoken) else None
        flagged = unclear(sc["say"], heard, sp, lang)
        middle, tail_cut = wordless_sound(clip, timings, sr)
        flagged += [f"sounds that aren't words at {a:.1f}-{b:.1f}s" for a, b in middle]
        if lang in ("hi", "hinglish"):
            flagged += [f"{w} (English number)" for w in english_numbers(heard)]
            import hindi_numbers
            n = max(1, len(_words(hindi_numbers.spell(sc["say"], lang))))
        else:
            n = max(1, len(_words(sc["say"])))
        score = 1 - len(flagged) / n
        if any(f.startswith(("sounds that", "extra words", "repeated")) for f in flagged):
            score = min(score, 0.5)          # babble is never acceptable: forces retakes, then the Polly voice
        report.append({"scene": i, "expected": sc["say"], "voice_text": sp, "heard": heard,
                       "unclear_words": flagged, "match": round(score, 2), "tail_cut": tail_cut})
        print(f"[listen-back] scene {i}: match {score:.0%}" + (f", unclear: {' '.join(flagged)}" if flagged else ""))
        print(f"   voice got: {sp}")
        print(f"   heard:     {heard}")
    return report
