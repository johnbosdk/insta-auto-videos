"""Voice engines. Picks the most realistic one that is set up, falls back to Kokoro.

config.json "voice": {"engine": "auto" | "google" | "azure" | "kokoro", ...}
  polly:  Amazon Polly generative / neural voices (secrets AWS_ACCESS_KEY_ID + AWS_SECRET_ACCESS_KEY,
          optional AWS_REGION, default us-east-1)
  google: Google Cloud Text-to-Speech, Chirp 3 HD voices (secret GOOGLE_TTS_KEY)
  azure:  Azure AI Speech neural voices (secrets AZURE_SPEECH_KEY + AZURE_SPEECH_REGION)
  kokoro: free open-source voice that runs on the computer itself (no account)
"auto" tries polly, google, azure (whichever has keys), then kokoro. A failing cloud call never stops a video:
that scene falls back to the next engine.
"""
import base64
import io
import json
import os
import re
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import requests
import soundfile as sf

SR = 24000
ROOT = Path(__file__).resolve().parent.parent

TAG = re.compile(r"\[[^\]]{1,40}\]|<(?:breath|short pause|long pause|pause|sigh|laugh|chuckle|gasp)>", re.I)


_PRON = None
DEV = "\u0900-\u0963\u0966-\u097F"                       # Hindi letters, not the । ॥ full stops
LATIN_VOICES = ("polly", "google", "azure", "gemini")
CHATTERBOX = ("chatterbox", "chatterbox_hi", "chatterbox_hi3")   # free, MIT (pipeline/chatterbox_voice.py)
VENV_VOICES = ("svara_f", "svara_m")       # free, Apache-2.0, own environment (pipeline/venv_voice.py)
VIDEO_VOICE = None      # set per video by the renderer, so one video keeps one voice   # bilingual: read English letters inside Hindi as English
LAST_SPOKEN = []                                         # what the voice was actually given, per scene


def _pron():
    global _PRON
    if _PRON is None:
        try:
            _PRON = json.loads((ROOT / "assets" / "pronunciation.json").read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            _PRON = {}
        _PRON["_en_norm"] = {_norm(k): v for k, v in _PRON.get("en_words", {}).items()}
    return _PRON


def _norm(w):
    """Lookup key that ignores nukta dots and zero-width joiners (फ़/फ, ज़/ज)."""
    import unicodedata
    w = unicodedata.normalize("NFD", w)
    return re.sub("[\u093C\u200C\u200D]", "", w)


def _plural(e):
    return e + ("es" if re.search(r"(s|sh|ch|x)$", e) else "s")


def english_for(word):
    """English spelling for an English word written in Hindi script, or None."""
    m = _pron()["_en_norm"]
    k = _norm(word)
    if k in m:
        return m[k]
    for suf in ("ों", "ें"):                                   # टावरों → towers, लाइटें → lights
        if k.endswith(suf) and k[: -len(suf)] in m:
            return _plural(m[k[: -len(suf)]])
    return None


def hindi_for(english):
    """Hindi-script spelling of an English word from the dictionary (for the listen-back check)."""
    pr = _pron()
    if "_rev" not in pr:
        pr["_rev"] = {}
        for k, v in pr.get("en_words", {}).items():
            pr["_rev"].setdefault(v.lower(), k)
    e = english.lower()
    if e in pr["_rev"]:
        return pr["_rev"][e]
    if e.endswith("s") and e[:-1] in pr["_rev"]:
        return pr["_rev"][e[:-1]] + "ों"
    return None


def _replace_words(text, mapping):
    for word, spoken in mapping.items():
        if re.search(f"[{DEV}]", word):
            text = re.sub(rf"(?<![{DEV}]){re.escape(word)}(?![{DEV}])", spoken, text)
        else:
            text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", spoken, text)
    return text


def voice_text(text, lang, engine="polly", extra=None):
    """What the voice should read, so every word is pronounced right. Captions keep the original text.

    extra: the script's own "pronounce" words ({"word": "how to say it"}), applied first.
    """
    pr = _pron()
    if extra:
        text = _replace_words(text, extra)
    if lang == "en":
        for pat, rep in pr.get("en_fix", []):
            text = re.sub(pat, rep, text)
        return text
    import hindi_numbers                                         # 27 -> सत्ताईस (voices read digits in English)
    text = hindi_numbers.spell(text, lang)
    for pat, rep in pr.get("hi_rules", []):                      # उड़ रहा → उड़् रहा ("ud raha")
        text = re.sub(pat, rep, text)
    text = _replace_words(text, pr.get("hi_say", {}))            # spellings picked by ear (पायलट → पाइलट)
    if engine in LATIN_VOICES:
        text = re.sub(f"[{DEV}]+", lambda m: english_for(m.group(0)) or m.group(0), text)
    elif engine == "kokoro":
        text = _replace_words(text, pr.get("hi_respell", {}))
    return text


def fix_pronunciation(text, lang, engine="polly", extra=None):
    return voice_text(text, lang, engine, extra)


def strip_tags(text):
    """Delivery tags like [short pause] or <breath> are only for expressive engines."""
    return re.sub(r"\s{2,}", " ", TAG.sub(" ", text)).strip()


DEFAULTS = {
    "engine": "auto",
    # Gemini TTS: acted, expressive narration (style direction + inline [pause]/<breath> tags)
    "gemini": {"model": "gemini-2.5-flash-preview-tts", "voice": "Charon",
               "style": ("You are a warm, curious Indian storyteller narrating a short explainer to a friend. "
                         "Sound genuinely amazed at the surprising parts, slow down slightly for key facts, "
                         "take natural breaths and pause where a human would.")},
    # Polly: Arjun / Kiara are Hindi generative voices; Kajal (neural) speaks Hindi + Indian English
    "polly": {"hi": ["Arjun", "generative", "hi-IN"], "hinglish": ["Arjun", "generative", "hi-IN"],
              "en": ["Matthew", "generative", "en-US"], "rate": None,
              # one per video, in turn (all three speak Hindi: tested 18 Dec 2026)
              "voices": {"hi": ["Arjun", "Kiara", "Kajal"], "hinglish": ["Arjun", "Kiara", "Kajal"]},
              # budget: at most $95 of AWS credits over the 183-day Free Plan (to 15 June 2027), so at most
              # ~$13 a month: generative ($30 per 1M chars) up to 380k chars, then neural Kajal ($16 per 1M)
              # up to 100k chars, then the free voice. 7 calendar months x $13 = $91 maximum.
              "monthly_free_chars": {"generative": 380000, "neural": 100000},
              "over_limit": {"hi": ["Kajal", "neural", "hi-IN"], "hinglish": ["Kajal", "neural", "hi-IN"],
                             "en": ["Kajal", "neural", "en-IN"]}},
    # one voice per video, taking turns across videos (the user liked all of them in the voice lab)
    # Svara-TTS scored well in the voice lab but misspoke words in a real video (16 Dec 2026), so it is out
    # 17 Dec 2026: the free Chatterbox/Kokoro voices babbled ("bacha bacha") and read numbers in English in
    # real posts, so Hindi and Hinglish use only AWS's generative voices, taking turns across videos.
    # 18 Dec 2026: Azure's Hindi voices (more natural); AWS's voices are the fallback when Azure isn't set up.
    "rotation": {"hinglish": ["azure"], "hi": ["azure"], "en": ["polly", "chatterbox", "kokoro"]},
    "google": {"hi": "hi-IN-Chirp3-HD-Charon", "hinglish": "hi-IN-Chirp3-HD-Charon", "en": "en-IN-Chirp3-HD-Charon",
               "rate": 1.08},
    "azure": {"hi": "hi-IN-MadhurNeural", "hinglish": "hi-IN-MadhurNeural", "en": "en-IN-PrabhatNeural",
              "rate": "+8%", "style": None,
              # 18 Dec 2026: the user picked Azure's expressive Arjun (MAI-Voice, preview) after a side-by-side test.
              # It works on the free F0 tier. If it fails, Madhur (standard neural) takes over for that line.
              "voices": {"hi": ["hi-IN-Arjun:MAI-Voice-2.1-Flash"], "hinglish": ["hi-IN-Arjun:MAI-Voice-2.1-Flash"]},
              "expressive_style": "excited", "fallback": "hi-IN-MadhurNeural"},
}


def voice_config():
    try:
        cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8")).get("voice", {})
    except Exception:  # noqa: BLE001
        cfg = {}
    out = json.loads(json.dumps(DEFAULTS))
    for k, v in cfg.items():
        if isinstance(v, dict):
            out.setdefault(k, {}).update(v)
        else:
            out[k] = v
    return out


def _to_sr(audio, sr):
    audio = np.asarray(audio, dtype=np.float32)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if sr != SR:
        import math
        n = int(math.ceil(len(audio) * SR / sr))
        audio = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)
    return audio


def gemini_tts(text, lang, vc):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    g = vc["gemini"]
    lang_hint = {"hi": "Speak in natural Hindi.", "hinglish": "Speak in natural, conversational Hindi (Hinglish).",
                 "en": "Speak in clear Indian English."}.get(lang, "")
    prompt = f"{g['style']} {lang_hint}\n\n{text}"
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": g["voice"]}}}}}
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{g['model']}:generateContent",
                      params={"key": key}, json=body, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"gemini tts {r.status_code}: {r.text[:200]}")
    part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
    pcm = np.frombuffer(base64.b64decode(part["data"]), dtype="<i2").astype(np.float32) / 32768
    m = re.search(r"rate=(\d+)", part.get("mimeType", ""))
    return _to_sr(pcm, int(m.group(1)) if m else 24000)


def google_tts(text, lang, vc):
    key = os.environ.get("GOOGLE_TTS_KEY")
    if not key:
        raise RuntimeError("GOOGLE_TTS_KEY not set")
    name = vc["google"][lang]
    body = {"input": {"text": text},
            "voice": {"languageCode": "-".join(name.split("-")[:2]), "name": name},
            "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": SR,
                            "speakingRate": vc["google"].get("rate", 1.0)}}
    r = requests.post(f"https://texttospeech.googleapis.com/v1/text:synthesize?key={key}", json=body, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"google tts {r.status_code}: {r.text[:200]}")
    audio, sr = sf.read(io.BytesIO(base64.b64decode(r.json()["audioContent"])), dtype="float32")
    return _to_sr(audio, sr)


def _tighten_pauses(audio, sr, max_pause=0.5):
    """The expressive voices sometimes hold 3-4 s silences; keep every pause to at most max_pause."""
    hop = max(1, int(0.02 * sr))
    n = len(audio) // hop
    if n == 0:
        return audio
    quiet = np.sqrt(np.mean(audio[:n * hop].reshape(n, hop) ** 2, axis=1)) < 0.01
    keep, run = [], 0
    for k in range(n):
        run = run + 1 if quiet[k] else 0
        if not quiet[k] or run * 0.02 <= max_pause:
            keep.append(audio[k * hop:(k + 1) * hop])
    return np.concatenate(keep + [audio[n * hop:]]).astype(np.float32)


def azure_tts(text, lang, vc):
    key, region = os.environ.get("AZURE_SPEECH_KEY"), os.environ.get("AZURE_SPEECH_REGION", "centralindia")
    if not key:
        raise RuntimeError("AZURE_SPEECH_KEY not set")
    az = vc["azure"]
    name = AZURE_VOICE if (AZURE_VOICE and lang in ("hi", "hinglish")) else az[lang]
    text = text.replace("\u0901", "\u0902")                 # ँ -> ं: Arjun misread अँधेरा ("andhera are"), 18 Dec 2026
    body = escape(text)                                     # the script's pause marks become real pauses
    for tag, ms in (("[short pause]", 300), ("[pause]", 650), ("&lt;breath&gt;", 200), ("&lt;break&gt;", 400)):
        body = body.replace(tag, f'<break time="{ms}ms"/>')
    body = re.sub(r"\[[^\]]*\]|&lt;/?[a-z_]+&gt;", "", body)   # any other tag is dropped, never read aloud

    def ssml_for(voice):
        loc = "-".join(voice.split("-")[:2])
        if "MAI-Voice" in voice:                            # expressive voice: style only (no rate change)
            style = az.get("expressive_style")
            inner = f'<mstts:express-as style="{style}">{body}</mstts:express-as>' if style else body
        else:
            inner = f'<prosody rate="{az.get("rate", "+0%")}">{body}</prosody>'
            if az.get("style"):
                inner = f'<mstts:express-as style="{az["style"]}">{inner}</mstts:express-as>'
        return (f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
                f'xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="{loc}">'
                f'<voice name="{voice}">{inner}</voice></speak>')

    import time as _time
    voices = [name] + ([az["fallback"]] if "MAI-Voice" in name and az.get("fallback") else [])
    last = ""
    for voice in voices:
        for attempt in range(4):                            # the free tier allows ~20 requests a minute
            r = requests.post(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
                              data=ssml_for(voice).encode("utf-8"),
                              headers={"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
                                       "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm",
                                       "User-Agent": "insta-auto-videos"}, timeout=60)
            if r.status_code != 429:
                break
            _time.sleep(15 * (attempt + 1))
        if r.status_code == 200 and len(r.content) > 2000:
            audio, sr = sf.read(io.BytesIO(r.content), dtype="float32")
            if "MAI-Voice" in voice:
                audio = _tighten_pauses(audio, sr)
            elif voice != name:
                global AZURE_FELL_BACK
                AZURE_FELL_BACK = True                      # the video is redone in this voice, one voice per video
                print(f"azure: expressive voice failed, this line used {voice}")
            return _to_sr(audio, sr)
        last = f"azure tts {r.status_code} ({voice}): {r.text[:200]}"
        print(last)
    raise RuntimeError(last)


PACE = {"slow": "100%", "normal": "110%", "fast": "118%"}
USAGE = ROOT / "state" / "voice_usage.json"


def _usage():
    from datetime import datetime, timezone
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    try:
        u = json.loads(USAGE.read_text())
    except Exception:  # noqa: BLE001
        u = {}
    if u.get("month") != month:
        u = {"month": month}
    return u


def _add_usage(key, n):
    u = _usage()
    u[key] = u.get(key, 0) + n
    USAGE.parent.mkdir(parents=True, exist_ok=True)
    USAGE.write_text(json.dumps(u, indent=1))


def to_ssml(text, rate=None, lang=None):
    """Turn a narration line (with optional [pause] / <breath> tags) into SSML with human pauses.

    In Hindi / Hinglish, English words (written in English letters by voice_text) are marked as Indian English,
    so the bilingual voice says them the English way ("pilot", not "pai-lot").
    """
    t = re.sub(r"<breath>|\[breath\]", "\x10", text, flags=re.I)
    t = re.sub(r"\[(long pause|pause)\]|<long pause>|<pause>", "\x11", t, flags=re.I)
    t = re.sub(r"\[short pause\]|<short pause>", "\x12", t, flags=re.I)
    t = TAG.sub(" ", t)
    if lang in ("hi", "hinglish"):
        t = re.sub(r"[A-Za-z][A-Za-z'’]*(?:[ -][A-Za-z][A-Za-z'’]*)*", lambda m: "\x13" + m.group(0) + "\x14", t)
    t = escape(t)
    t = (t.replace("\x10", '<break time="250ms"/>').replace("\x11", '<break time="550ms"/>')
          .replace("\x12", '<break time="300ms"/>').replace("\x13", '<lang xml:lang="en-IN">').replace("\x14", "</lang>"))
    t = re.sub(r"(\.\.\.|…)", r'\1<break time="380ms"/>', t)                 # suspense dots
    t = re.sub(r"([?!।])(\s+)", r'\1<break time="320ms"/>\2', t)            # after questions / sentences
    t = re.sub(r"(\.)(\s+)", r'\1<break time="260ms"/>\2', t)
    t = re.sub(r"(,)(\s+)", r'\1<break time="110ms"/>\2', t)
    if rate:
        t = f'<prosody rate="{rate}">{t}</prosody>'
    return f"<speak>{t}</speak>"


def polly_tts(text, lang, vc, pace=None):
    if not os.environ.get("AWS_ACCESS_KEY_ID"):
        raise RuntimeError("AWS keys not set")
    import subprocess
    import boto3
    voice, engine, code = vc["polly"][lang]
    if POLLY_VOICE and lang in ("hi", "hinglish") and engine == "generative":
        voice = POLLY_VOICE                                              # this video's turn of the three
    plain = strip_tags(text)
    limit = vc["polly"].get("monthly_free_chars", {}).get(engine)
    if limit and _usage().get(f"polly_{engine}", 0) + len(plain) > limit:
        fb = vc["polly"].get("over_limit")                                # e.g. Kajal neural (bigger free tier)
        if not fb:
            raise RuntimeError(f"monthly {engine} voice budget used up")
        voice, engine, code = fb[lang] if isinstance(fb, dict) else fb
        limit2 = vc["polly"].get("monthly_free_chars", {}).get(engine)
        if limit2 and _usage().get(f"polly_{engine}", 0) + len(plain) > limit2:
            raise RuntimeError("monthly Polly voice budget used up")
    client = boto3.client("polly", region_name=os.environ.get("AWS_REGION", "us-east-1"))
    kw = dict(VoiceId=voice, Engine=engine, LanguageCode=code, OutputFormat="mp3", SampleRate="24000")
    rate = PACE.get(pace or "normal") or vc["polly"].get("rate")
    attempts = [dict(Text=to_ssml(text, rate, lang), TextType="ssml"), dict(Text=to_ssml(text, None, lang), TextType="ssml"),
                dict(Text=to_ssml(text), TextType="ssml"), dict(Text=plain)]
    last = None
    for a in attempts:                                                    # some voices reject parts of SSML
        try:
            r = client.synthesize_speech(**a, **kw)
            break
        except Exception as e:  # noqa: BLE001
            last = e
    else:
        raise last
    _add_usage(f"polly_{engine}", len(plain))
    mp3 = r["AudioStream"].read()
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", str(SR), "pipe:1"],
                         input=mp3, capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32).copy()


_kokoro = None


def kokoro_tts(text, lc):
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        models = Path(os.environ.get("KOKORO_DIR", ROOT / "models"))
        _kokoro = Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))
    audio, sr = _kokoro.create(text, voice=lc["voice"], speed=lc["speed"], lang=lc["kokoro_lang"])
    return _to_sr(audio, sr)


POLLY_VOICE = None   # which of the Polly voices this video uses (set by pick_video_voice)
AZURE_VOICE = None   # which of the Azure voices this video uses (set by pick_video_voice)
AZURE_FELL_BACK = False   # set when the expressive voice failed on a line


def pick_video_voice(lang, n_posted, forced=None):
    """The voice for the next video: the rotation in voice_config()["rotation"], skipping voices that
    aren't set up here. n_posted (videos posted so far) makes consecutive videos take turns."""
    if forced:
        return forced
    rot = (voice_config().get("rotation") or {}).get(lang) or []
    usable = []
    for e in rot:
        if e == "polly" and not os.environ.get("AWS_ACCESS_KEY_ID"):
            continue
        if e == "azure" and not os.environ.get("AZURE_SPEECH_KEY"):
            continue
        if e in CHATTERBOX:
            import chatterbox_voice
            if not chatterbox_voice.available():
                continue
        if e in VENV_VOICES:
            import venv_voice
            if not venv_voice.available(e):
                continue
        usable.append(e)
    if not usable and lang in ("hi", "hinglish") and os.environ.get("AWS_ACCESS_KEY_ID"):
        usable = ["polly"]                                              # Azure not set up: AWS's voices
    pick = usable[n_posted % len(usable)] if usable else (forced or None)
    global POLLY_VOICE, AZURE_VOICE
    vs = (voice_config().get("polly", {}).get("voices") or {}).get(lang)
    POLLY_VOICE = vs[n_posted % len(vs)] if vs else None                 # also used if Azure fails
    av = (voice_config().get("azure", {}).get("voices") or {}).get(lang)
    AZURE_VOICE = av[n_posted % len(av)] if (pick == "azure" and av) else None
    return pick


def engines_in_order(vc):
    base = _engines_in_order(vc)
    if VIDEO_VOICE:
        return [VIDEO_VOICE] + [e for e in base if e != VIDEO_VOICE]
    return base


def _engines_in_order(vc):
    e = vc.get("engine", "auto")
    if e == "auto":
        order = []
        if os.environ.get("GEMINI_API_KEY"):
            order.append("gemini")
        if os.environ.get("AWS_ACCESS_KEY_ID"):
            order.append("polly")
        if os.environ.get("GOOGLE_TTS_KEY"):
            order.append("google")
        if os.environ.get("AZURE_SPEECH_KEY"):
            order.append("azure")
        return order + ["kokoro"]
    if e == "azure" and os.environ.get("AWS_ACCESS_KEY_ID"):
        return ["azure", "polly", "kokoro"]                          # Azure down: AWS's voice, not a free one
    return [e] + (["kokoro"] if e != "kokoro" else [])


def speak(text, lang, lc, log=print, pace=None, extra=None):
    """Returns (float32 mono audio at 24 kHz, engine name). extra: the script's "pronounce" words."""
    vc = voice_config()
    original = text
    errors = []
    for eng in engines_in_order(vc):
        text = voice_text(original, lang, eng, extra)
        LAST_SPOKEN.append(text)
        if lang != "en" and re.search(r"\d", strip_tags(text)):     # a digit here would be read in English
            try:
                import qa
                qa.NOTES["spoken_digits"].append(strip_tags(text)[:70])
            except Exception:  # noqa: BLE001
                pass
        try:
            if eng == "gemini":
                return gemini_tts(text, lang, vc), eng
            text_plain = strip_tags(text)
            if eng == "polly":
                return polly_tts(text, lang, vc, pace), eng
            if eng in CHATTERBOX:
                import chatterbox_voice
                return chatterbox_voice.speak(text_plain, lang, eng), eng
            if eng in VENV_VOICES:
                import venv_voice
                return venv_voice.speak(text_plain, lang, eng), eng
            if eng == "google":
                return google_tts(text_plain, lang, vc), eng
            if eng == "azure":
                return azure_tts(text, lang, vc), eng          # keeps the pause marks: they become real pauses
            return kokoro_tts(text_plain, lc), "kokoro"
        except Exception as e:  # noqa: BLE001
            errors.append(f"{eng}: {e}")
            print(f"voice engine {eng} failed, trying the next one: {str(e)[:300]}")
    raise RuntimeError("all voice engines failed: " + "; ".join(errors))


# ------------------------------------------------------------------ Gemini voices (user's pick, 22 Dec 2026)
GEMINI_REEL_VOICES = ["Puck", "Aoede"]          # male and female, on alternate videos
_SOUNDS = ("laugh", "sigh", "gasp", "breath", "chuckle", "short pause", "long pause", "cough")


def _gemini_line(text, lang, extra):
    """Gemini performs <laugh>-style tags and reads [square] ones aloud, so convert the script's pause marks."""
    text = text.replace("[short pause]", "<short pause>").replace("[pause]", "<short pause>")
    text = re.sub(r"\[[^\]]*\]", "", text)
    text = voice_text(text, lang, "gemini", extra)
    return re.sub(r"<([^>]+)>", lambda m: m.group(0) if m.group(1).lower() in _SOUNDS else "", text).strip()


def _split_at_pauses(audio, lines):
    """Cut one long take into len(lines) scenes: at the pauses that best match each line's share of the words."""
    n = len(lines)
    hop = int(0.02 * SR)
    frames = len(audio) // hop
    rms = np.sqrt(np.mean(audio[:frames * hop].reshape(frames, hop) ** 2, axis=1))
    quiet = rms < max(0.008, 0.05 * np.percentile(rms, 95))
    pauses, k = [], 0                                   # (middle in seconds, length in seconds)
    while k < frames:
        if quiet[k]:
            j = k
            while j < frames and quiet[j]:
                j += 1
            if (j - k) >= 9 and k > 0 and j < frames:
                pauses.append(((k + j) / 2 * 0.02, (j - k) * 0.02))
            k = j
        else:
            k += 1
    if len(pauses) < n - 1:
        raise RuntimeError(f"only {len(pauses)} pauses for {n} scenes")
    total = len(audio) / SR
    size = np.array([len(strip_tags(x)) + 4 for x in lines], float)
    want = size / size.sum() * total
    # best[i][p]: lowest cost when scene i ends at pause p
    cost = lambda i, a, b: (b - a - want[i]) ** 2
    best = [{p: (cost(0, 0, t) - 2.0 * d, None) for p, (t, d) in enumerate(pauses)}]
    for i in range(1, n - 1):
        row = {}
        for p, (t, d) in enumerate(pauses):
            opts = [(v + cost(i, pauses[q][0], t) - 2.0 * d, q) for q, (v, _) in best[i - 1].items() if q < p]
            if opts:
                row[p] = min(opts)
        best.append(row)
    cuts = []
    if n > 1:
        p = min(best[n - 2], key=lambda q: best[n - 2][q][0] + cost(n - 1, pauses[q][0], total))
        for i in range(n - 2, -1, -1):
            cuts.append(int(pauses[p][0] * SR))
            p = best[i][p][1]
    edges = [0] + cuts[::-1] + [len(audio)]
    return [audio[a:b] for a, b in zip(edges, edges[1:])]


def gemini_reel(scenes, lang, voice, extra=None):
    """The whole reel in ONE request (the free tier allows only a few a day), cut into one clip per scene.
    Returns (clips, spoken lines); raises if it can't, so the usual voice takes over."""
    key = os.environ.get("GEMINI_WRITER_KEY")
    if not key:
        raise RuntimeError("GEMINI_WRITER_KEY not set")
    lines = [_gemini_line(sc["say"], lang, extra) for sc in scenes]
    body = {"contents": [{"parts": [{"text": " <long pause> ".join(lines)}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    import time as _time
    last = ""
    for model in ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts") * 2:
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                          headers={"x-goog-api-key": key}, json=body, timeout=240)
        if r.status_code == 200:
            part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm = np.frombuffer(base64.b64decode(part["data"]), dtype="<i2").astype(np.float32) / 32768
            m = re.search(r"rate=(\d+)", part.get("mimeType", ""))
            audio = _to_sr(pcm, int(m.group(1)) if m else 24000)
            clips = [_tighten_pauses(c, SR) for c in _split_at_pauses(audio, lines)]
            print(f"gemini voice {voice} ({model}): {len(clips)} scenes, {len(audio) / SR:.1f} s")
            return clips, lines
        last = f"gemini tts {r.status_code} ({model}): {r.text[:200]}"
        print(last)
        _time.sleep(40)
    raise RuntimeError(last)
