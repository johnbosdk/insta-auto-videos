#!/usr/bin/env python3
"""Render one script (queue/*.json) into a vertical Instagram Reel.

Built for watch time:
- the hook is on screen from the very first frame (it doubles as the cover),
- a real photo per scene (Wikimedia Commons, credited) with slow zoom and pan,
  a zoom "punch", flash and whoosh on every cut,
- word-by-word captions that pop on the spoken word,
- a generated beat (no music licences needed) that ducks under the voice,
- a short tail so the video loops straight back into the hook.

Output: out/<id>.mp4, out/<id>.jpg (cover) and out/<id>.meta.json (incl. photo credits).
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 24000
BW, BH = int(W * 1.18), int(H * 1.18)          # oversized canvas for zoom/pan
ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
MODELS = Path(os.environ.get("KOKORO_DIR", ROOT / "models"))
EMOJI_FONTS = ["/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", str(FONTS / "NotoColorEmoji.ttf")]


# ---- fonts that can actually draw the text (a font without a letter draws empty boxes instead)
FALLBACK_FONTS = ["NotoSansDevanagari-ExtraBold.ttf", "NotoSansDevanagari-Bold.ttf", "Poppins-Bold.ttf"]
_CMAPS = {}
_IGNORE = {0x200C, 0x200D, 0xFE0F}          # joiners and the emoji style mark draw nothing anyway


def missing_chars(name, text):
    """Letters of `text` that the bundled font `name` has no shape for."""
    if name not in _CMAPS:
        from fontTools.ttLib import TTFont
        _CMAPS[name] = set(TTFont(str(FONTS / name)).getBestCmap())
    cm = _CMAPS[name]
    return sorted({c for c in str(text) if not c.isspace() and ord(c) not in cm and ord(c) not in _IGNORE})


def font_for(name, text):
    """`name` if it can draw every letter of `text`, else the first bundled font that can
    (letters that no bundled font can draw, such as emoji, are left out by drawable())."""
    text = drawable(text, name, quiet=True)
    if not missing_chars(name, text):
        return name
    for alt in FALLBACK_FONTS:
        if not missing_chars(alt, text):
            print(f"font: {name} can't draw {''.join(missing_chars(name, text))!r}, using {alt}")
            return alt
    return name


def drawable(text, name, quiet=False):
    """`text` without letters that no bundled font can draw (rather than showing empty boxes)."""
    bad = set(missing_chars(name, text))
    if not bad:
        return text
    for alt in FALLBACK_FONTS:
        bad &= set(missing_chars(alt, text))
    if bad and not quiet:
        print(f"font: no font can draw {''.join(sorted(bad))!r}; left out of {text!r}")
        import qa
        qa.note_dropped(text, sorted(bad))
    return re.sub(r"\s{2,}", " ", "".join(c for c in str(text) if c not in bad)).strip()

LANGS = {
    "en": {"voice": "am_michael", "kokoro_lang": "en-us", "speed": 1.1,
           "head_font": "ArchivoBlack-Regular.ttf", "ui_font": "Poppins-Bold.ttf",
           "cap_font": "Poppins", "cap_size": 116, "chunk_chars": 16},
    # Hinglish: spoken Hindi (Devanagari "say" for the voice), Roman-script captions ("say_roman")
    "hinglish": {"voice": "hm_omega", "kokoro_lang": "hi", "speed": 1.08,
                 "head_font": "ArchivoBlack-Regular.ttf", "ui_font": "Poppins-Bold.ttf",
                 "cap_font": "Poppins", "cap_size": 108, "chunk_chars": 17},
    "hi": {"voice": "hm_omega", "kokoro_lang": "hi", "speed": 1.05,
           "head_font": "NotoSansDevanagari-ExtraBold.ttf", "ui_font": "NotoSansDevanagari-Bold.ttf",
           "cap_font": "Noto Sans Devanagari", "cap_size": 118, "chunk_chars": 14},
}

# (background top, background bottom, accent, blob colour)
THEMES = [
    ("#0b1026", "#1d3b8f", "#ffd60a", "#3a86ff"),
    ("#160a2b", "#5b21b6", "#22d3ee", "#c026d3"),
    ("#04241f", "#0f766e", "#fde047", "#14b8a6"),
    ("#240909", "#9a3412", "#fef08a", "#f97316"),
    ("#0a0f1c", "#334155", "#f472b6", "#6366f1"),
    ("#111827", "#065f46", "#a3e635", "#10b981"),
]

LEAD, GAP, TAIL = 0.08, 0.12, 0.35
CAP_MARGIN_V = 540            # caption baseline ~y=1380, inside Instagram's safe area
CLEAN = False                 # set from config "clean_layout" at render time
PHOTO_CY = 965                # centre of the framed photo card (between headline and captions)


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ease_out(x):
    return 1 - (1 - x) ** 3


def ease_out_back(x, s=1.7):
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def smooth(x):
    return x * x * (3 - 2 * x)


# ================================================================= audio

def trim(a, thr=0.012, pad=int(0.03 * SR)):
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx) == 0:
        return a
    return a[max(0, idx[0] - pad): min(len(a), idx[-1] + pad)]


VOICE_USED = []


SPOKEN = []


RANDOM_VOICES = ("chatterbox", "chatterbox_hi", "chatterbox_hi3", "svara_f", "svara_m")


def retake_unclear(asr, clips, scenes, lc, lang, extra, finish, tries=5):
    """Re-record each scene in which the listen-back check heard unclear words and keep the clearest take.
    Only for voices that come out different on every take (Polly and Kokoro would repeat the same audio)."""
    import tts
    from asr_check import check
    eng = VOICE_USED[-1] if VOICE_USED else None
    expressive = eng == "azure" and "MAI-Voice" in (tts.AZURE_VOICE or "")   # comes out different on every take
    if not asr or not (eng in RANDOM_VOICES or expressive):
        return asr
    for i, rep in enumerate(asr):
        best = rep
        for t in range(tries):
            if not best.get("unclear_words"):
                break
            print(f"retake {t + 1} of scene {i} (unclear: {' '.join(best['unclear_words'])})")
            tts.VIDEO_VOICE = eng
            try:
                audio, used = tts.speak(scenes[i]["say"], lang, lc, pace=scenes[i].get("pace"), extra=extra)
            except Exception as e:  # noqa: BLE001
                print(f"retake failed: {e}")
                break
            finally:
                tts.VIDEO_VOICE = None
            if used != eng:
                break
            clip = finish(trim(np.asarray(audio, dtype=np.float32)), scenes[i])
            r = check([clip], [scenes[i]], lang, [tts.LAST_SPOKEN[-1]])[0]
            r["scene"] = i
            if len(r["unclear_words"]) < len(best["unclear_words"]):
                best, clips[i] = r, clip
                SPOKEN[len(SPOKEN) - len(scenes) + i] = tts.LAST_SPOKEN[-1]
        asr[i] = best
    return asr


def synth_voice(scenes, lc, lang="en", extra=None, voice=None):
    """One voice for the whole video: if the chosen voice fails part-way, every scene is redone
    with the voice that took over."""
    import tts
    tts.VIDEO_VOICE = voice
    for attempt in range(2):
        out, used, spoken = [], [], []
        for sc in scenes:
            audio, eng = tts.speak(sc["say"], lang, lc, pace=sc.get("pace"), extra=extra)
            used.append(eng)
            spoken.append(tts.LAST_SPOKEN[-1])
            out.append(trim(np.asarray(audio, dtype=np.float32)))
        fell_back = getattr(tts, "AZURE_FELL_BACK", False)    # Arjun failed on a line and Madhur stood in
        if (len(set(used)) == 1 and not fell_back) or attempt == 1:
            break
        if fell_back:
            tts.AZURE_FELL_BACK = False
            tts.AZURE_VOICE = tts.voice_config()["azure"].get("fallback", "hi-IN-MadhurNeural")
            print(f"expressive voice failed on a line, redoing every scene with {tts.AZURE_VOICE}")
            continue
        tts.VIDEO_VOICE = next(e for e in used if e != tts.VIDEO_VOICE)
        print(f"voice changed part-way, redoing every scene with {tts.VIDEO_VOICE}")
    tts.VIDEO_VOICE = None
    VOICE_USED.extend(used)
    SPOKEN.extend(spoken)
    print(f"voice: {used[0]}" + (f" ({tts.POLLY_VOICE})" if used[0] == "polly" and tts.POLLY_VOICE else "")
          + (f" ({tts.AZURE_VOICE})" if used[0] == "azure" and tts.AZURE_VOICE else ""))
    return out


def polish_voice(v):
    """Gentle broadcast-style polish: remove rumble, add presence, even out loud and soft words."""
    import scipy.signal as ss
    b, a = ss.butter(2, 80 / (SR / 2), "highpass")
    v = ss.lfilter(b, a, v).astype(np.float32)
    b, a = ss.butter(2, [2500 / (SR / 2), 6000 / (SR / 2)], "bandpass")
    v = v + 0.18 * ss.lfilter(b, a, v).astype(np.float32)          # a touch of clarity
    env = np.maximum(np.convolve(np.abs(v), np.ones(240) / 240, mode="same"), 1e-4)
    thr = np.percentile(env, 97) * 0.8
    gain = np.where(env > thr, (thr / env) ** 0.25, 1.0)            # tame only the loudest peaks
    gain = np.convolve(gain, np.ones(120) / 120, mode="same")
    return (v * gain).astype(np.float32)


PROGS = [[[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]],   # Am F C G
         [[50, 53, 57], [46, 50, 53], [53, 57, 60], [48, 52, 55]],   # Dm Bb F C
         [[52, 55, 59], [48, 52, 55], [55, 59, 62], [50, 54, 57]],   # Em C G D
         [[45, 48, 52], [53, 57, 60], [48, 52, 55], [55, 59, 62]]]   # Am F C G (low)


def make_beat(total, seed):
    """Light, modern beat: kick, clap, hats, bass and a soft chord pad."""
    rng = np.random.default_rng(seed)
    bpm = int(rng.integers(94, 112))
    beat = 60 / bpm
    n = int(total * SR) + SR
    drums = np.zeros(n, np.float32)
    tonal = np.zeros(n, np.float32)

    def add(buf, sig, t, gain):
        i = int(t * SR)
        if 0 <= i < n:
            seg = sig[: n - i]
            buf[i:i + len(seg)] += seg * gain

    kt = np.arange(int(0.32 * SR)) / SR
    kick = (np.sin(2 * np.pi * np.cumsum(48 + 95 * np.exp(-kt * 32)) / SR) * np.exp(-kt * 10)).astype(np.float32)
    st = np.arange(int(0.2 * SR)) / SR
    nz = rng.standard_normal(len(st)).astype(np.float32)
    nz -= np.convolve(nz, np.ones(5) / 5, "same").astype(np.float32)
    clap = ((nz * 0.8 + 0.25 * np.sin(2 * np.pi * 200 * st)) * np.exp(-st * 24)).astype(np.float32)
    ht = np.arange(int(0.045 * SR)) / SR
    hn = rng.standard_normal(len(ht)).astype(np.float32)
    hn -= np.convolve(hn, np.ones(3) / 3, "same").astype(np.float32)
    hat = (hn * np.exp(-ht * 90)).astype(np.float32)

    chords = PROGS[int(rng.integers(len(PROGS)))]
    nbeats = int(total / beat) + 2
    for b in range(nbeats):
        t = b * beat
        pos = b % 4
        if pos in (0, 2):
            add(drums, kick, t, 0.6)
        if pos == 3 and rng.random() < 0.35:
            add(drums, kick, t + beat / 2, 0.4)
        if pos in (1, 3):
            add(drums, clap, t, 0.2)
        add(drums, hat, t + beat / 2, 0.08)
        add(drums, hat, t, 0.035)
        root = chords[(b // 4) % 4][0] - 24
        f = 440 * 2 ** ((root - 69) / 12)
        bt = np.arange(int(beat * 0.9 * SR)) / SR
        bass = ((np.sin(2 * np.pi * f * bt) + 0.3 * np.sin(4 * np.pi * f * bt)) * np.exp(-bt * 3.5)).astype(np.float32)
        if pos in (0, 2) or rng.random() < 0.25:
            add(tonal, bass, t, 0.22)
    bar = 4 * beat
    tt_all = np.arange(n) / SR
    for ci in range(int(total / bar) + 2):
        s = int(ci * bar * SR)
        if s >= n:
            break
        e = min(n, int(((ci + 1) * bar + 0.6) * SR))
        tt = tt_all[s:e] - ci * bar
        env = np.minimum(1, tt / 0.5) * np.clip((bar + 0.6 - tt) / 0.6, 0, 1)
        for note in chords[ci % 4]:
            fr = 440 * 2 ** ((note - 69) / 12)
            for det in (-0.8, 0.8):
                tonal[s:e] += (np.sin(2 * np.pi * (fr + det) * tt) * env * 0.03).astype(np.float32)
    return (drums + tonal)[: int(total * SR)]


def whoosh(seed):
    rng = np.random.default_rng(seed)
    n = int(0.32 * SR)
    noise = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(20) / 20, mode="same")
    tt = np.arange(n) / SR
    env = np.minimum(1, tt / 0.1) * np.exp(-np.maximum(0, tt - 0.1) / 0.07)
    return (noise * env * 0.45).astype(np.float32)


def true_peaks(x, blk, up=4):
    """Peak of each block of blk samples, measured on a 4x oversampled copy (peaks between samples count too)."""
    n = len(x)
    X = np.fft.rfft(x.astype(np.float64))
    y = np.fft.irfft(np.concatenate([X, np.zeros(n * up // 2 + 1 - len(X))]), n * up) * up
    nb = int(math.ceil(n / blk))
    return np.pad(np.abs(y), (0, nb * blk * up - len(y))).reshape(nb, blk * up).max(axis=1)


def peak_limit(x, ceiling=0.79, attack_ms=5, release_db_per_ms=0.1):
    """Look-ahead true-peak limiter: turns the gain down smoothly just before a peak instead of bending the waveform.
    27 Dec 2026: the old tanh curve let peaks reach 0 dBFS and the AAC encode then went to +3.3..+3.8 dBFS on
    every Blender reel (57-109 clipped spots each, heard as crackle on loud words). Ceiling 0.79 = -2 dBTP."""
    x = np.asarray(x, np.float32)
    if len(x) < 2:
        return np.clip(x, -ceiling, ceiling)
    blk = max(1, SR // 1000)                                       # 1 ms blocks
    nb = int(math.ceil(len(x) / blk))
    a = true_peaks(x, blk)
    need = np.minimum(1.0, ceiling / np.maximum(a, 1e-9))          # gain each block needs
    A = max(2, int(attack_ms))
    pad = np.pad(need, (A, A), constant_values=1.0)
    gmin = np.lib.stride_tricks.sliding_window_view(pad, 2 * A + 1).min(axis=1)   # look ahead and behind
    h = A - 1
    k = np.ones(2 * h + 1) / (2 * h + 1)
    g = np.convolve(np.pad(gmin, (h, h), constant_values=1.0), k, mode="valid")    # smooth attack, still <= need
    rel = 10 ** (release_db_per_ms * (blk * 1000 / SR) / 20)
    for i in range(1, nb):                                         # slow release: gain may only rise gently
        if g[i] > g[i - 1] * rel:
            g[i] = g[i - 1] * rel
    centers = (np.arange(nb) + 0.5) * blk
    gs = np.interp(np.arange(len(x)), centers, g).astype(np.float32)
    return np.clip(x * gs, -ceiling, ceiling).astype(np.float32)


def normalize_loudness(x, target=-14.0):
    """One gain for the whole video (keeps the natural loud/soft variation), then a look-ahead peak limiter."""
    try:
        import pyloudnorm as pyln
        lufs = pyln.Meter(SR).integrated_loudness(x.astype(np.float64))
        if np.isfinite(lufs):
            x = x * (10 ** ((target - lufs) / 20))
    except Exception:  # noqa: BLE001
        return peak_limit(x / max(1e-6, np.max(np.abs(x))) * 0.8)
    y = peak_limit(x)
    try:                                                           # limiting made it quieter: one top-up, limited again
        short = target - pyln.Meter(SR).integrated_loudness(y.astype(np.float64))
        if np.isfinite(short) and 0.2 < short < 3:
            y = peak_limit(x * (10 ** (short / 20)))
    except Exception:  # noqa: BLE001
        pass
    return y


MUSIC_LIB = ROOT / "assets" / "music"
# which library moods suit each subject area (tracks made with ACE-Step 1.5, MIT; see pipeline/music_lab.py)
MOOD_FOR = {"space": ["wonder", "mystery"], "science": ["curious", "wonder"], "tech": ["tech", "curious"],
            "transport": ["epic", "upbeat"], "nature": ["wonder", "calm"], "money": ["upbeat", "calm"],
            "sport": ["upbeat", "desi"], "food": ["desi", "calm"], "history": ["mystery", "epic"],
            "places": ["desi", "wonder"], "everyday": ["curious", "upbeat"]}


def library_music(total, seed, category=None):
    """A track from assets/music (looped and faded to length), or None to use the generated beat."""
    meta = MUSIC_LIB / "library.json"
    try:
        lib = [x for x in json.loads(meta.read_text()) if (MUSIC_LIB / x["file"]).exists()] if meta.exists() else []
        if not lib:
            return None
        pool = [x for x in lib if x.get("mood") in MOOD_FOR.get(category or "", [])] or lib
        try:
            from common import posted_records
            turn = len(posted_records())
        except Exception:  # noqa: BLE001
            turn = seed
        pick = pool[turn % len(pool)]                              # take turns through the matching tracks
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(MUSIC_LIB / pick["file"]), "-f", "f32le", "-ac", "1",
                              "-ar", str(SR), "pipe:1"], capture_output=True, check=True).stdout
        m = np.frombuffer(pcm, np.float32).copy()
        n = int(total * SR)
        if len(m) < SR * 5:
            return None
        if len(m) < n:                                             # loop with a short crossfade
            xf = int(0.5 * SR)
            out = m.copy()
            while len(out) < n:
                ramp = np.linspace(0, 1, xf, dtype=np.float32)
                out[-xf:] = out[-xf:] * (1 - ramp) + m[:xf] * ramp
                out = np.concatenate([out, m[xf:]])
            m = out
        m = m[:n]
        fi, fo = int(0.4 * SR), int(1.2 * SR)
        m[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
        m[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
        print(f"music: {pick['file']}")
        return m
    except Exception as e:  # noqa: BLE001
        print(f"music library not used ({e})")
        return None


SFX_CATALOGUE = ROOT / "assets" / "sfx-catalogue.txt"   # `earshot sounds`: id, length, what it is
AMBIENCE_S = 8.0       # catalogue sounds this long or longer are backgrounds (rain, waves); shorter ones are moments


def sfx_catalogue():
    out = {}
    try:
        for line in SFX_CATALOGUE.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^(\S+/\S+)\s+([\d.]+) s\s+(.*)$", line)
            if m:
                out[m.group(1)] = (float(m.group(2)), m.group(3))
    except OSError:
        pass
    return out


def scene_sfx(scenes, starts, total, n, seed, work):
    """Optional sound effects, only where the writer asked for one (scene "sfx": an earshot id).

    Backgrounds (rain, waves, an engine) fill their scene quietly under the voice; a moment sound (a
    riser, an impact) is placed so its loudest point lands on the scene's first word. Returns
    (background track, moments track, scenes whose cut whoosh is replaced)."""
    amb, hits, no_whoosh = np.zeros(n, np.float32), np.zeros(n, np.float32), set()
    want = [(i, sc["sfx"]) for i, sc in enumerate(scenes or []) if sc.get("sfx")]
    if not want:
        return amb, hits, no_whoosh
    import shutil
    import soundfile as sf
    from scipy.signal import resample_poly
    cat, ends, made = sfx_catalogue(), starts[1:] + [total], []
    exe = shutil.which("earshot")
    for i, sid in want:
        if not exe or sid not in cat:
            print(f"scene {i}: sound effect '{sid}' skipped ({'earshot not installed' if not exe else 'not in the catalogue'})")
            continue
        long_ = cat[sid][0] >= AMBIENCE_S
        dur = ends[i] - starts[i] + 0.4
        out = Path(work) / f"sfx-{i}.wav"
        cmd = [exe, "make", "--sound", sid, "--seed", str((seed + i) % 2_000_000_000), "--mono", "-o", str(out)] + \
              (["--dur", f"{max(dur, 2):.2f}"] if long_ else [])
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
            if r.returncode != 0:
                raise RuntimeError((r.stderr or r.stdout).strip()[-300:])
            x, sr = sf.read(out, dtype="float32")
        except Exception as e:  # noqa: BLE001
            print(f"scene {i}: sound effect '{sid}' failed: {e}")
            try:
                import qa
                qa.note_layout(f"sound effect {sid} left out: {str(e)[:120]}")
            except Exception:  # noqa: BLE001
                pass
            continue
        if x.ndim > 1:
            x = x.mean(axis=1)
        if sr != SR:
            g = math.gcd(int(sr), SR)
            x = resample_poly(x, SR // g, int(sr) // g).astype(np.float32)
        if long_:
            k = int(dur * SR)
            x = np.tile(x, int(math.ceil(k / max(1, len(x)))))[:k]
            f = min(int(0.4 * SR), k // 3)
            x[:f] *= np.linspace(0, 1, f, dtype=np.float32)
            x[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
            x *= 0.025 / (np.sqrt(np.mean(x ** 2)) or 1.0)           # quiet: keeps the voice 25+ dB clear (tested)
            a = int(starts[i] * SR)
            amb[a:a + len(x)] += x[: max(0, n - a)]
        else:
            x *= 0.24 / (np.max(np.abs(x)) or 1.0)                   # ~11 dB under the voice's peaks
            peak = int(np.argmax(np.abs(x)))
            a = int((starts[i] - 0.05) * SR) - peak
            if a < 0:
                x, a = x[-a:], 0
            hits[a:a + len(x)] += x[: max(0, n - a)]
            no_whoosh.add(i)
        made.append(f"{i}:{sid}")
    try:
        import qa
        qa.NOTES["audio"]["sfx"] = made
    except Exception:  # noqa: BLE001
        pass
    print(f"sound effects: {made or 'none'}")
    return amb, hits, no_whoosh


SOLEMN = False   # set per video from the script's "solemn": true (news about deaths or disasters)


def build_audio(clips, seed, category=None, scenes=None, work=None):
    starts, t = [], LEAD
    for c in clips:
        starts.append(t)
        t += len(c) / SR + GAP
    total = t - GAP + TAIL
    n = int(total * SR)
    voice = np.zeros(n, np.float32)
    for s, c in zip(starts, clips):
        i = int(s * SR)
        voice[i:i + len(c)] += c[: n - i]
    voice *= 0.85 / (np.max(np.abs(voice)) or 1.0)
    # The music library (full songs) sat in the same range as the voice and sounded too loud (16 Dec 2026),
    # so it is off: every video uses the mild generated beat, as in the first videos. "music_library": true
    # in config.json turns it back on.
    try:
        use_library = json.loads((ROOT / "config.json").read_text()).get("music_library", False)
    except Exception:  # noqa: BLE001
        use_library = False
    music = library_music(total, seed, category) if use_library and not SOLEMN else None
    from_library = music is not None
    if music is None and SOLEMN:
        # 18 Dec 2026: news about people who died gets no beat: a quiet, slow low pad under the voice
        tt = np.arange(n, dtype=np.float32) / SR
        music = sum(np.sin(2 * np.pi * f * tt) * a for f, a in ((110.0, 1.0), (164.8, 0.6), (220.0, 0.35)))
        music = (music * (0.6 + 0.4 * np.sin(2 * np.pi * tt / 9.0))).astype(np.float32)
    if music is None:
        music = make_beat(total, seed)
    music = np.pad(music, (0, max(0, n - len(music))))[:n]
    level = 0.035 if SOLEMN else 0.025 if from_library else 0.07   # a full track sits lower than the soft beat
    if VOICE_USED and VOICE_USED[-1] == "gemini":
        level *= 0.75                                  # Gemini takes are quieter: keep the music 21+ dB under
    music *= level / (np.sqrt(np.mean(music ** 2)) or 1.0)   # ~ -23 dBFS beat, -27 track, -29 solemn
    env = np.convolve(np.abs(voice), np.ones(1800) / 1800, mode="same")
    env = np.clip(env / (np.max(env) or 1) * 3, 0, 1)
    music *= (1 - (0.75 if from_library else 0.62) * env).astype(np.float32)   # duck under speech
    amb, hits, no_whoosh = scene_sfx(scenes, starts, total, n, seed, work or ROOT / "out")
    if np.any(amb):
        on = np.convolve((amb != 0).astype(np.float32), np.ones(4800) / 4800, mode="same")
        music *= (1 - 0.4 * on).astype(np.float32)                 # the beat steps back while a background plays
        amb *= (1 - 0.8 * env).astype(np.float32)                  # and the background ducks under speech too
    hits *= (1 - 0.5 * env).astype(np.float32)                    # a riser dips under words; its peak sits in the pause
    try:
        import qa
        if np.any(amb) or np.any(hits):
            # Measured on this video's real voice: turn the sound effects down until the voice is 25+ dB clear
            # (a real voice has pauses a background fills, so a fixed level isn't enough). Too quiet to matter -> out.
            g = 1.0
            while qa.speech_band_snr(voice, music + g * (amb + hits), SR) < 25 and g > 0.35:
                g *= 0.8
            if qa.speech_band_snr(voice, music + g * (amb + hits), SR) < 25:
                g = 0.0
                qa.note_layout("sound effects left out: they couldn't be quiet enough under this voice")
            amb, hits = amb * g, hits * g
            qa.NOTES["audio"]["sfx_gain"] = round(g, 2)
            print(f"sound effects level: x{g:.2f}")
        bed = music + amb
        qa.NOTES["audio"]["music_snr_db"] = qa.speech_band_snr(voice, bed + hits, SR)   # everything under the voice
    except Exception as e:  # noqa: BLE001
        bed = music + amb
        print(f"music level check skipped: {e}")
    fx = np.zeros(n, np.float32)
    w = whoosh(seed)
    for k, s in enumerate(starts[1:], 1):
        if SOLEMN:                                                 # no whooshes on a solemn video
            break
        if k in no_whoosh:                                         # a moment sound replaces this cut's whoosh
            continue
        i = max(0, int((s - 0.1) * SR))
        fx[i:i + len(w)] += w[: n - i]
    mix = voice + bed + fx + hits
    mix = normalize_loudness(mix)
    hop = SR // FPS
    nf = int(math.ceil(total * FPS)) + 1
    vpad = np.pad(voice, (0, max(0, nf * hop - n)))
    loud = np.sqrt(np.mean(vpad[: nf * hop].reshape(nf, hop) ** 2, axis=1))
    loud = loud / (np.percentile(loud[loud > 0], 95) if np.any(loud > 0) else 1.0)
    return mix, starts, total, np.clip(loud, 0, 1.5)


# ================================================================= captions (ASS)

def ass_time(t):
    cs = int(round(max(0, t) * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def ass_color(rgb):
    r, g, b = rgb
    return f"&H00{b:02X}{g:02X}{r:02X}"


def word_times(text, start, dur):
    words = text.split()
    weights = [len(w) + 2 + (3 if re.search(r"[,.!?;:।]$", w) else 0) for w in words]
    tot = sum(weights) or 1
    out, t = [], start
    for w, wt in zip(words, weights):
        out.append((w, t))
        t += dur * wt / tot
    return out


def build_ass(scenes, clips, starts, total, lc, accent, path):
    hl = ass_color(accent)
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}",
        "WrapStyle: 0", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Cap,{lc['cap_font']},{lc['cap_size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,"
        f"-1,0,0,0,100,100,0,0,1,{10 if CLEAN else 8},{4 if CLEAN else 3},2,60,60,{CAP_MARGIN_V},1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for i, (sc, clip, st) in enumerate(zip(scenes, clips, starts)):
        dur = len(clip) / SR
        scene_end = starts[i + 1] if i + 1 < len(starts) else total
        groups, cur = [], []
        from tts import strip_tags
        for w, t in word_times(strip_tags(sc.get("say_roman") or sc["say"]), st + 0.02, dur - 0.05):
            if cur and len(" ".join(x[0] for x in cur + [(w, t)])) > lc["chunk_chars"]:
                groups.append(cur)
                cur = []
            cur.append((w, t))
            if re.search(r"[,.!?;:।]$", w):
                groups.append(cur)
                cur = []
        if cur:
            groups.append(cur)
        g_ends = [g[0][1] for g in groups[1:]] + [scene_end]
        for g, g_end in zip(groups, g_ends):
            clean = [re.sub(r"[{}\\]", "", re.sub(r"[,.;:]+$", "", w)) for w, _ in g]
            for j, (_, t0) in enumerate(g):
                t1 = g[j + 1][1] if j + 1 < len(g) else g_end
                parts = [(r"{\c" + hl + r"&\fscx124\fscy124\t(0,110,\fscx110\fscy110)}" + wd + r"{\r}")
                         if k == j else wd for k, wd in enumerate(clean)]
                lines.append(f"Dialogue: 0,{ass_time(t0)},{ass_time(t1)},Cap,,0,0,0,,{' '.join(parts)}")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


# ================================================================= visuals

def shade_map():
    """Darkening profile so text stays readable on any photo."""
    y = np.linspace(0, 1, BH, dtype=np.float32)[:, None]
    x = np.linspace(-1, 1, BW, dtype=np.float32)[None, :]
    s = (0.86 - 0.26 * np.exp(-((y - 0.40) / 0.17) ** 2) - 0.24 * np.exp(-((y - 0.71) / 0.07) ** 2)
         - 0.32 * np.clip((0.12 - y) / 0.12, 0, 1) - 0.4 * np.clip((y - 0.86) / 0.14, 0, 1))
    s = s * (1 - 0.18 * x ** 2)
    return np.clip(s, 0.18, 1)[:, :, None].astype(np.float32)


CAP_SCRIM_Y = 1120
_c = np.exp(-((np.linspace(0, 1, 520) - 0.5) / 0.28) ** 2)
CAP_SCRIM = np.zeros((520, W, 4), np.uint8)
CAP_SCRIM[..., 3] = (_c * 120).astype(np.uint8)[:, None]

SHADE = None
_a = (np.clip(1 - np.linspace(0, 1, 600), 0, 1) ** 1.6 * 170).astype(np.uint8)
TOP_SCRIM = np.zeros((600, W, 4), np.uint8)
TOP_SCRIM[..., 3] = _a[:, None]


def cover_fit(img, w, h):
    ih, iw = img.shape[:2]
    s = max(w / iw, h / ih)
    img = cv2.resize(img, (max(w, int(iw * s + 0.5)), max(h, int(ih * s + 0.5))),
                     interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    y0, x0 = (img.shape[0] - h) // 2, (img.shape[1] - w) // 2
    return img[y0:y0 + h, x0:x0 + w]


def grade(img, sat=1.15):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    hsv[..., 1] = cv2.convertScaleAbs(hsv[..., 1], alpha=sat)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def rounded_mask(w, h, r):
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (r, 0), (w - r - 1, h - 1), 255, -1)
    cv2.rectangle(m, (0, r), (w - 1, h - r - 1), 255, -1)
    for cx, cy in ((r, r), (w - r - 1, r), (r, h - r - 1), (w - r - 1, h - r - 1)):
        cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m


def prep_photo(img, framed):
    """Returns (background canvas BW x BH, optional BGRA photo card for the framed layout)."""
    global SHADE
    if SHADE is None:
        SHADE = shade_map()
    img = grade(img)
    if not framed:
        bg = cover_fit(img, BW, BH)
        return (bg.astype(np.float32) * SHADE).astype(np.uint8), None
    # landscape photo: blurred full-bleed background + sharp framed photo card
    small = cv2.GaussianBlur(cover_fit(img, BW // 4, BH // 4), (0, 0), 9)
    bg = cv2.resize(small, (BW, BH), interpolation=cv2.INTER_CUBIC)
    bg = (bg.astype(np.float32) * SHADE * 0.62).astype(np.uint8)
    ih, iw = img.shape[:2]
    chh = int(min(540, 980 * ih / iw))
    cw = int(min(980, chh * iw / ih))
    photo = cover_fit(img, cw, chh)
    pad = 40
    mask = rounded_mask(cw, chh, 34)
    card = np.zeros((chh + 2 * pad, cw + 2 * pad, 4), np.uint8)
    shadow = np.zeros(card.shape[:2], np.uint8)
    shadow[pad + 14:pad + 14 + chh, pad:pad + cw] = mask
    card[..., 3] = (cv2.GaussianBlur(shadow, (0, 0), 16).astype(np.float32) * 0.75).astype(np.uint8)
    inner = card[pad:pad + chh, pad:pad + cw]
    m = mask[..., None].astype(np.float32) / 255
    inner[..., :3] = (photo * m).astype(np.uint8)
    inner[..., 3] = np.maximum(inner[..., 3], mask)
    return bg, card


def gradient_bg(theme, seed):
    top, bot, accent, blob2 = map(hex2rgb, theme)
    yy = np.linspace(0, 1, BH, dtype=np.float32)[:, None, None]
    img = np.repeat(np.array(top, np.float32) * (1 - yy) + np.array(bot, np.float32) * yy, BW, axis=1)
    rng = np.random.default_rng(seed)
    q = np.zeros((BH // 4, BW // 4, 3), np.float32)
    for col, r in ((accent, 95), (blob2, 120), (blob2, 80)):
        cx, cy = int(rng.uniform(0.1, 0.9) * q.shape[1]), int(rng.uniform(0.1, 0.9) * q.shape[0])
        layer = np.zeros_like(q)
        cv2.circle(layer, (cx, cy), r, tuple(float(c) for c in col), -1, cv2.LINE_AA)
        q += cv2.GaussianBlur(layer, (0, 0), 45) * 0.28
    img = np.clip(img + cv2.resize(q, (BW, BH), interpolation=cv2.INTER_CUBIC), 0, 255)
    vy = np.linspace(-1, 1, BH)[:, None]
    vx = np.linspace(-1, 1, BW)[None, :]
    img *= (1 - 0.45 * np.clip(vx ** 2 * 0.6 + vy ** 2, 0, 1))[:, :, None]
    return cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_RGB2BGR)


def emoji_image(ch, size):
    for p in EMOJI_FONTS:
        if Path(p).exists():
            try:
                f = ImageFont.truetype(p, 109)
                im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
                ImageDraw.Draw(im).text((80, 80), ch, font=f, anchor="mm", embedded_color=True)
                bbox = im.getbbox()
                if not bbox:
                    return None
                im = im.crop(bbox)
                s = size / max(im.size)
                return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
            except Exception:  # noqa: BLE001
                return None
    return None


def layout_words(text, font_path, max_w, max_lines, start_size, min_size=52):
    tokens = [(raw.replace("*", ""), "*" in raw) for raw in text.split()]
    size = start_size
    while True:
        f = ImageFont.truetype(str(font_path), size)
        sp = f.getlength(" ")
        lines, cur, cur_w = [], [], 0
        for word, acc in tokens:
            ww = f.getlength(word)
            if cur and cur_w + sp + ww > max_w:
                lines.append((cur, cur_w))
                cur, cur_w = [], 0
            cur_w = cur_w + (sp if cur else 0) + ww
            cur.append((word, acc, ww))
        if cur:
            lines.append((cur, cur_w))
        if (len(lines) <= max_lines and all(w <= max_w for _, w in lines)) or size <= min_size:
            return f, lines, sp, size
        size -= 6


def pill(draw, cx, y, text, font, fill, color, pad_x=34, pad_y=16):
    tw = font.getlength(text)
    asc, desc = font.getmetrics()
    h = asc + desc + 2 * pad_y
    x0 = cx - tw / 2 - pad_x
    draw.rounded_rectangle((x0, y, x0 + tw + 2 * pad_x, y + h), radius=h / 2, fill=fill)
    draw.text((cx, y + h / 2), text, font=font, fill=color, anchor="mm")
    return h


def wrap_even(text, font, max_w):
    """One line if it fits, else two lines of about equal width (no single word left hanging)."""
    words = text.split()
    if font.getlength(text) <= max_w or len(words) < 2:
        return [text]
    best = min(range(1, len(words)), key=lambda k: max(font.getlength(" ".join(words[:k])),
                                                         font.getlength(" ".join(words[k:]))))
    return [" ".join(words[:best]), " ".join(words[best:])]


def wrap_simple(text, font, max_w):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and font.getlength(t) > max_w:
            out.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        out.append(cur)
    return out[:2]


# One low-key follow line in the last scene: a reason to follow, never a like/comment/share ask.
# It shows on screen and is spoken at the START of the last scene, so the video still ends on the line that
# loops back into the hook. The wording takes turns from video to video. Each entry is (on screen, spoken);
# for Hinglish the voice reads Devanagari while the screen and captions use Roman letters.
FOLLOW_LINE = {
    "hinglish": [
        ("Aise aur interesting facts jaanne ke liye hume follow karein",
         "ऐसे और इंटरेस्टिंग फ़ैक्ट्स जानने के लिए हमें फ़ॉलो करें।"),
        ("Aisi aur mazedaar jaankari ke liye hume follow karein",
         "ऐसी और मज़ेदार जानकारी के लिए हमें फ़ॉलो करें।"),
        ("Roz naye interesting facts ke liye hume follow karein",
         "रोज़ नए इंटरेस्टिंग फ़ैक्ट्स के लिए हमें फ़ॉलो करें।"),
        ("Aise aur kamaal ke facts jaanne ke liye hume follow karein",
         "ऐसे और कमाल के फ़ैक्ट्स जानने के लिए हमें फ़ॉलो करें।"),
        ("Aise aur hairaan karne wale facts ke liye hume follow karein",
         "ऐसे और हैरान करने वाले फ़ैक्ट्स के लिए हमें फ़ॉलो करें।"),
        ("Duniya ke aise aur raaz jaanne ke liye hume follow karein",
         "दुनिया के ऐसे और राज़ जानने के लिए हमें फ़ॉलो करें।")],
    "hi": [(t, t + "।") for t in [
        "ऐसे और दिलचस्प तथ्य जानने के लिए हमें फ़ॉलो करें",
        "ऐसी और मज़ेदार जानकारी के लिए हमें फ़ॉलो करें",
        "रोज़ नए दिलचस्प तथ्यों के लिए हमें फ़ॉलो करें",
        "ऐसे और कमाल के तथ्य जानने के लिए हमें फ़ॉलो करें",
        "ऐसे और हैरान करने वाले तथ्यों के लिए हमें फ़ॉलो करें",
        "दुनिया के ऐसे और राज़ जानने के लिए हमें फ़ॉलो करें"]],
    "en": [(t, t + ".") for t in [
        "Follow us for more interesting facts like this",
        "For more fun facts like this, follow us",
        "Follow us for a new interesting fact every day",
        "Want more facts like this? Follow us",
        "Follow us for more amazing facts"]],
}


BOTH_FOLLOW = {
    "hinglish": ("Aise aur facts ke liye follow ya subscribe karein",
                 "ऐसे और facts के लिए follow या subscribe करें।"),
    "hi": ("ऐसे और तथ्यों के लिए follow या subscribe करें", "ऐसे और तथ्यों के लिए follow या subscribe करें।"),
}


def follow_line(lang, n_posted, cfg=None):
    """This video's follow line as (on screen, spoken): the next wording in turn for its language."""
    pool = {**FOLLOW_LINE, **((cfg or {}).get("follow_line") or {})}.get(lang) or FOLLOW_LINE["en"]
    pool = [pool] if isinstance(pool, (str, tuple)) else pool
    item = pool[n_posted % len(pool)]
    return (item, item) if isinstance(item, str) else tuple(item)


def with_spoken_follow(scenes, follow):
    """The scenes with the spoken follow line added at the start of the last scene (a copy)."""
    if not follow or not scenes:
        return scenes
    show, say = follow
    last = dict(scenes[-1])
    last["say"] = f"{say} [short pause] {last['say']}"
    if last.get("say_roman"):
        last["say_roman"] = f"{show}. {last['say_roman']}"
    return list(scenes[:-1]) + [last]


def scene_card(sc, lc, accent, photo_mode, send_prompt=None, handle=None, follow=None):
    """Headline (+ emoji when there's no photo, + badge, + share prompt) as a cropped BGRA array."""
    cw, ch = W, 1150
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    y = 30
    if sc.get("badge"):
        bf = font_for(lc["ui_font"], sc["badge"])
        y += pill(ImageDraw.Draw(card), cw / 2, y, drawable(sc["badge"], bf),
                  ImageFont.truetype(str(FONTS / bf), 46), accent + (255,), (15, 15, 20, 255)) + 30
    if photo_mode == "none" and sc.get("emoji"):
        ei = emoji_image(sc["emoji"], 210)
        if ei is not None:
            card.alpha_composite(ei, ((cw - ei.width) // 2, y))
            y += ei.height + 46
    big = {"framed": 90, "svg": 84, "3d": 84}.get(photo_mode, 104)
    text_layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dt, ds = ImageDraw.Draw(text_layer), ImageDraw.Draw(shadow)
    lines, line_h = [], 0
    if (sc.get("show") or "").strip():
        hf = font_for(lc["head_font"], sc["show"].replace("*", ""))
        font, lines, sp, size = layout_words(drawable(sc["show"], hf), FONTS / hf, 940, 3, big)
        line_h = int(size * 1.2)
    for words, lw in lines:
        x = (cw - lw) / 2
        for word, acc, ww in words:
            ds.text((x + 4, y + 7), word, font=font, fill=(0, 0, 0, 215))
            ds.text((x, y), word, font=font, fill=(0, 0, 0, 150), stroke_width=10, stroke_fill=(0, 0, 0, 150))
            dt.text((x, y), word, font=font, fill=(accent + (255,)) if acc else (255, 255, 255, 255))
            x += ww + sp
        y += line_h
    if follow:   # one follow line only: never "like", "comment" or "share" (engagement bait)
        y += 34
        ff = font_for(lc["ui_font"], follow)
        f4 = ImageFont.truetype(str(FONTS / ff), 42)
        a4, d4 = f4.getmetrics()
        for ln in wrap_even(drawable(follow, ff), f4, 900):      # long wordings wrap onto two even lines
            dt.text((cw / 2, y + 30), ln, font=f4, fill=(255, 255, 255, 255), anchor="mm",
                    stroke_width=7, stroke_fill=(0, 0, 0, 210))
            y += a4 + d4 + 6
        y += 8
    if handle:   # channel tag
        y += 30 if not follow else 4
        f3 = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), 38)
        dt.text((cw / 2, y + 30), f"@{handle}", font=f3, fill=accent + (255,), anchor="mm",
                stroke_width=6, stroke_fill=(0, 0, 0, 200))
        y += 70
    card.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12)))
    card.alpha_composite(text_layer)
    bbox = card.getbbox() or (0, 0, cw, ch)
    return cv2.cvtColor(np.array(card.crop(bbox)), cv2.COLOR_RGBA2BGRA), bbox


def brand_mark(name, accent):
    """The channel's small mark in the top-right corner of every frame (19 Dec 2026), like big explainer channels."""
    f = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), 30)
    tw = int(f.getlength(name))
    im = Image.new("RGBA", (tw + 74, 58), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, tw + 72, 56), radius=28, fill=(10, 12, 18, 150))
    d.ellipse((18, 19, 36, 37), fill=accent + (255,))
    d.text((48, 28), name, font=f, fill=(255, 255, 255, 230), anchor="lm")
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGBA2BGRA)


def top_label(label, accent, lc):
    im = Image.new("RGBA", (W, 320), (0, 0, 0, 0))
    lf = font_for(lc["ui_font"], label)
    font = ImageFont.truetype(str(FONTS / lf), 40)
    pill(ImageDraw.Draw(im), W / 2, 196, drawable(label, lf).upper(), font, accent + (235,), (15, 15, 20, 255),
         pad_x=32, pad_y=12)
    bbox = im.getbbox()
    return cv2.cvtColor(np.array(im.crop(bbox)), cv2.COLOR_RGBA2BGRA), bbox


def blend(dst, bgra, x, y, mult=1.0):
    h, w = bgra.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0 or mult <= 0:
        return
    src = bgra[y0 - y:y1 - y, x0 - x:x1 - x]
    a = src[:, :, 3:4].astype(np.uint16)
    if mult < 1:
        a = (a * int(mult * 255)) // 255
    roi = dst[y0:y1, x0:x1]
    roi[:] = ((src[:, :, :3].astype(np.uint16) * a + roi.astype(np.uint16) * (255 - a)) // 255).astype(np.uint8)


def view(canvas, zoom, px, py):
    """Crop an oversized canvas with sub-pixel zoom/pan (smooth Ken Burns)."""
    ch_, cw_ = canvas.shape[:2]
    M = np.float32([[1 / zoom, 0, cw_ / 2 + px - W / (2 * zoom)],
                    [0, 1 / zoom, ch_ / 2 + py - H / (2 * zoom)]])
    return cv2.warpAffine(canvas, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_REFLECT)


# ================================================================= illustrated scenes (SVG)

def _svg_with_css(svg, css):
    i = svg.find(">", svg.find("<svg"))
    return svg[:i + 1] + f"<style>{css}</style>" + svg[i + 1:]


def prep_svg(svg):
    """Rasterise an original 1080x1920 SVG drawing at the oversized canvas size.

    class="glow" elements pulse softly, class="blink" elements flash like a strobe.
    """
    import cairosvg

    def rast(css):
        png = cairosvg.svg2png(bytestring=_svg_with_css(svg, css).encode("utf-8"),
                               output_width=W, output_height=H, background_color="#000000")
        return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)

    has_glow = 'class="glow' in svg or "class='glow" in svg or " glow" in svg
    has_blink = 'blink' in svg
    off = ".glow{opacity:.28}.blink{opacity:0}"
    return {"base": rast(off),
            "glow": rast(".blink{opacity:0}") if has_glow else None,
            "blink": rast(".glow{opacity:.28}") if has_blink else None}


def svg_frame(layers, t):
    canvas = layers["base"]
    if layers["glow"] is not None:
        g = 0.5 + 0.5 * math.sin(2 * math.pi * t / 1.4)
        canvas = cv2.addWeighted(layers["base"], 1 - g, layers["glow"], g, 0)
    if layers["blink"] is not None:
        ph = t % 1.1
        if ph < 0.09 or 0.2 < ph < 0.27:            # double flash, like an aircraft strobe
            canvas = cv2.max(canvas, layers["blink"])
    return canvas


SVG_NS = "http://www.w3.org/2000/svg"


def split_svg(svg, ids):
    """Cut the animated groups (top-level elements with these ids) out of a drawing.

    Returns (background svg without them, {id: svg containing only that element + defs}).
    """
    import copy
    import xml.etree.ElementTree as ET
    ET.register_namespace("", SVG_NS)
    root = ET.fromstring(svg)
    defs = [c for c in root if c.tag.endswith("defs")]
    parts = {}
    for el in list(root):
        eid = el.get("id")
        if eid in ids:
            sp = ET.Element(root.tag, root.attrib)
            for d in defs:
                sp.append(copy.deepcopy(d))
            sp.append(copy.deepcopy(el))
            parts[eid] = ET.tostring(sp, encoding="unicode")
            root.remove(el)
    return ET.tostring(root, encoding="unicode"), parts


def raster_sprite(svg):
    import cairosvg
    png = cairosvg.svg2png(bytestring=svg.encode("utf-8"), output_width=W, output_height=H)
    img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)
    if img is None or img.shape[2] != 4:
        return None
    pts = cv2.findNonZero(img[:, :, 3])
    if pts is None:
        return None
    x, y, w, h = cv2.boundingRect(pts)
    return img[y:y + h, x:x + w].copy(), x, y


EASES = {"linear": lambda p: p, "in": lambda p: p * p, "out": ease_out,
         "inout": smooth, "back": lambda p: ease_out_back(p)}


def anim_state(a, ts):
    """Position offset, rotation (deg), scale and opacity of one animated element at scene time ts."""
    t0 = float(a.get("from", 0.0))
    t1 = max(t0 + 0.05, float(a.get("to", t0 + 1.0)))
    dur = t1 - t0
    if a.get("loop") and ts >= t0:
        p = ((ts - t0) % dur) / dur
    else:
        p = min(1.0, max(0.0, (ts - t0) / dur))
    p = EASES.get(a.get("ease", "inout"), smooth)(p)
    dx = dy = 0.0
    if "path" in a and len(a["path"]) >= 2:
        pts = a["path"]
        seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        L = sum(seg) or 1
        d, i = p * L, 0
        while i < len(seg) - 1 and d > seg[i]:
            d -= seg[i]
            i += 1
        f = d / (seg[i] or 1)
        x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f
        y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
        dx, dy = x - pts[0][0], y - pts[0][1]
    elif "move" in a:
        dx, dy = a["move"][0] * p, a["move"][1] * p
    ang = float(a.get("rotate", 0)) * p + float(a.get("spin", 0)) * ts
    s0, s1 = (a.get("scale") or [1, 1])[:2]
    sc = s0 + (s1 - s0) * p
    a0, a1 = (a.get("fade") or [1, 1])[:2]
    alpha = a0 + (a1 - a0) * p
    if "bob" in a:
        amp, per = (a["bob"] + [1.6])[:2] if isinstance(a["bob"], list) else (a["bob"], 1.6)
        dy += amp * math.sin(2 * math.pi * ts / per)
    if "shake" in a:
        dx += float(a["shake"]) * math.sin(ts * 47) * math.cos(ts * 13)
    ent = a.get("enter")
    if ent:
        if ts < t0:
            return dx, dy, ang, sc, 0.0
        k = min(1.0, (ts - t0) / 0.45)
        if ent == "pop":
            sc *= max(0.01, ease_out_back(k))
            alpha *= min(1.0, k * 3)
        elif ent == "fade":
            alpha *= k
        elif ent.startswith("slide"):
            off = (1 - ease_out(k)) * 420
            ddx, ddy = {"slide_left": (off, 0), "slide_right": (-off, 0),
                        "slide_up": (0, off), "slide_down": (0, -off)}.get(ent, (0, off))
            dx, dy = dx + ddx, dy + ddy
            alpha *= min(1.0, k * 2)
        elif ent == "draw":                       # wipe in from left to right
            alpha *= 1.0
    ext = a.get("exit")
    if ext and "exit_at" in a and ts >= float(a["exit_at"]):
        k = min(1.0, (ts - float(a["exit_at"])) / 0.35)
        alpha *= 1 - k
        if ext == "pop":
            sc *= 1 - 0.9 * k
    return dx, dy, ang, sc, max(0.0, min(1.0, alpha))


def draw_sprite(canvas, spr, state, pivot=None, wipe=None):
    img, x0, y0 = spr
    dx, dy, ang, sc, alpha = state
    if alpha <= 0.01 or sc <= 0.01:
        return
    h, w = img.shape[:2]
    cx, cy = pivot if pivot else (x0 + w / 2, y0 + h / 2)
    r = math.radians(ang)
    L = np.array([[sc * math.cos(r), -sc * math.sin(r)], [sc * math.sin(r), sc * math.cos(r)]])
    tr = L @ np.array([x0 - cx, y0 - cy]) + np.array([cx + dx, cy + dy])
    corners = (L @ np.array([[0, w, w, 0], [0, 0, h, h]])).T + tr
    bx0, by0 = np.floor(corners.min(axis=0)).astype(int)
    bx1, by1 = np.ceil(corners.max(axis=0)).astype(int)
    bx0, by0 = max(bx0, 0), max(by0, 0)
    bx1, by1 = min(bx1, canvas.shape[1]), min(by1, canvas.shape[0])
    if bx1 <= bx0 or by1 <= by0:
        return
    M = np.hstack([L, (tr - np.array([bx0, by0]))[:, None]]).astype(np.float32)
    src = img
    if wipe is not None and wipe < 1:
        src = img.copy()
        src[:, int(w * max(0.0, wipe)):, 3] = 0
    out = cv2.warpAffine(src, M, (bx1 - bx0, by1 - by0), flags=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    region = canvas[by0:by1, bx0:bx1]
    a = out[:, :, 3:4].astype(np.uint16)
    if alpha < 1:
        a = (a * int(alpha * 255)) // 255
    region[:] = ((out[:, :, :3].astype(np.uint16) * a + region.astype(np.uint16) * (255 - a)) // 255).astype(np.uint8)


def callout_sprite(co, lc, accent):
    tf = font_for("ArchivoBlack-Regular.ttf", co.get("title", ""))
    sf_ = font_for(lc["ui_font"], co.get("text", ""))
    title = drawable(co.get("title", ""), tf).upper()
    text = drawable(co.get("text", ""), sf_)
    ft = ImageFont.truetype(str(FONTS / tf), 50)
    fs = ImageFont.truetype(str(FONTS / sf_), 36)
    lines = wrap_simple(text, fs, 520) if text else []
    tw = max([ft.getlength(title)] + [fs.getlength(l) for l in lines]) if (title or lines) else 100
    bw_ = int(tw + 64)
    a1, d1 = ft.getmetrics()
    a2, d2 = fs.getmetrics()
    th = (a1 + d1 + 20) if title else 0
    sh = (len(lines) * (a2 + d2 + 4) + 24) if lines else 0
    im = Image.new("RGBA", (bw_ + 20, th + sh + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = 10
    if title:
        d.rounded_rectangle((10, y, 10 + bw_, y + th), radius=18, fill=(245, 245, 245, 250))
        d.text((10 + bw_ / 2, y + th / 2 + 2), title, font=ft, fill=(20, 22, 30, 255), anchor="mm")
        y += th - 6
    if lines:
        d.rounded_rectangle((10, y, 10 + bw_, y + sh), radius=16, fill=(18, 20, 30, 240),
                            outline=accent + (255,), width=3)
        yy = y + 12
        for ln in lines:
            d.text((10 + bw_ / 2, yy + (a2 + d2) / 2), ln, font=fs, fill=accent + (255,), anchor="mm")
            yy += a2 + d2 + 4
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGBA2BGRA)


def place_box(ax, ay, bw_, bh_, side):
    gap = 170
    if side == "down":
        cx, cy = ax, ay + gap + bh_ / 2
    elif side == "left":
        cx, cy = ax - gap - bw_ / 2, ay - 60
    elif side == "right":
        cx, cy = ax + gap + bw_ / 2, ay - 60
    else:
        cx, cy = ax, ay - gap - bh_ / 2
    cx = min(max(cx, 40 + bw_ / 2), W - 40 - bw_ / 2)
    cy = min(max(cy, 530 + bh_ / 2), 1230 - bh_ / 2)
    return cx, cy


_CALLOUT_FITS = {}


def draw_callouts(frame, sprites, callouts, ts, where, accent_bgr, avoid=(), floor_y=0):
    placed = list(avoid)
    for spr, co in zip(sprites, callouts):
        pt = where(co)
        if pt is None:
            continue
        ax, ay = pt
        bh_, bw_ = spr.shape[:2]
        cx, cy = place_box(ax, ay, bw_, bh_, co.get("side", "up"))
        cy = max(cy, floor_y + bh_ / 2)                  # never on top of the headline block
        for _ in range(12):                      # nudge apart boxes that would overlap
            hit = [q for q in placed if abs(q[0] - cx) < (q[2] + bw_) / 2 + 16 and abs(q[1] - cy) < (q[3] + bh_) / 2 + 12]
            if not hit:
                break
            q = hit[0]
            cx += 40 if cx >= q[0] else -40
            cx = min(max(cx, 40 + bw_ / 2), W - 40 - bw_ / 2)
            if abs(q[0] - cx) < (q[2] + bw_) / 2 + 16 and (cx <= 40 + bw_ / 2 or cx >= W - 40 - bw_ / 2):
                cy = q[1] + (q[3] + bh_) / 2 + 16 if cy >= q[1] else q[1] - (q[3] + bh_) / 2 - 16
        key = id(spr)
        if key not in _CALLOUT_FITS:                     # decided once, so a card never flickers
            overlap = any(abs(q[0] - cx) < (q[2] + bw_) / 2 and abs(q[1] - cy) < (q[3] + bh_) / 2 for q in placed)
            off = cy + bh_ / 2 > 1250 or cx - bw_ / 2 < 0 or cx + bw_ / 2 > W
            _CALLOUT_FITS[key] = not (overlap or off)
            if not _CALLOUT_FITS[key]:
                import qa
                qa.note_layout(f"label card '{co.get('title', '')}' left out: "
                               + ("it would cover other text" if overlap else "no room on screen"))
        if not _CALLOUT_FITS[key]:
            continue
        placed.append((cx, cy, bw_, bh_))
        t0 = float(co.get("at", 0.3))
        if ts < t0:
            continue
        k = min(1.0, (ts - t0) / 0.32)
        # leader line grows from the point to the box
        ex, ey = ax + (cx - ax) * k, ay + (cy - ay) * k
        cv2.line(frame, (int(ax), int(ay)), (int(ex), int(ey)), (255, 255, 255), 4, cv2.LINE_AA)
        r = int(14 + 6 * math.sin(ts * 6))
        cv2.circle(frame, (int(ax), int(ay)), r + 8, accent_bgr, 3, cv2.LINE_AA)
        cv2.circle(frame, (int(ax), int(ay)), 10, (255, 255, 255), -1, cv2.LINE_AA)
        if k > 0.35:
            sc_ = 0.7 + 0.3 * ease_out_back(min(1.0, (k - 0.35) / 0.65))
            img = cv2.resize(spr, None, fx=sc_, fy=sc_, interpolation=cv2.INTER_LINEAR)
            blend(frame, img, int(cx - img.shape[1] / 2), int(cy - img.shape[0] / 2))


# ================================================================= main

def load_photos(scenes, out_dir):
    credits, photos = [], []
    cache = Path(out_dir) / "images"
    for sc in scenes:
        img, cred = None, None
        if sc.get("svg") or "same_as" in sc:
            photos.append(None)
            continue
        if sc.get("image_file") and Path(sc["image_file"]).exists():
            img = cv2.imread(sc["image_file"])
        elif sc.get("image") or sc.get("image_query"):
            from images import fetch
            img, cred = fetch(title=sc.get("image"), query=sc.get("image_query"), cache=cache)
        if img is None:
            photos.append(None)
            continue
        ih, iw = img.shape[:2]
        photos.append(prep_photo(img, framed=(ih / iw) < 1.15))
        if cred and cred not in credits:
            credits.append(cred)
    return photos, credits


def clip_card_wh(w, h):
    """Size of the framed card for a landscape clip (same rule as photos)."""
    chh = int(min(540, 980 * h / w))
    return int(min(980, chh * w / h)), chh


def ai_clip(src, dur, out_dir):
    """Fits a ~4 s AI clip to the scene: slowed down a little if the scene is longer (played forward then
    backward if it is much longer), scaled to the canvas, 30 fps, muted. Returns the path or None."""
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                           capture_output=True, text=True)
        length = float(r.stdout.strip() or 0)
        if length < 1:
            return None
        pingpong = dur / length > 1.8
        # a dark clip gets lifted (the first seconds decide whether people keep watching)
        cap = cv2.VideoCapture(str(src))
        ok, fr0 = cap.read()
        cap.release()
        lum = float(cv2.cvtColor(fr0, cv2.COLOR_BGR2GRAY).mean()) if ok else 128.0
        lift = f"eq=gamma={min(1.6, 1.0 + (85 - lum) / 85):.2f}," if lum < 85 else ""
        f = max(1.0, dur / ((2 * length if pingpong else length) - 0.05))
        ow, oh = BW + BW % 2, BH + BH % 2
        chain = ("[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1:a=0[c];[c]" if pingpong else "[0:v]") + \
            f"setpts={f:.4f}*PTS,{lift}scale={ow}:{oh}:flags=lanczos,unsharp=5:5:0.5,fps=30,setsar=1[v]"
        out = Path(out_dir) / f"ai-{Path(src).stem}-{dur:.2f}.mp4"
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-filter_complex", chain, "-map", "[v]",
               "-t", f"{dur:.2f}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
               "-pix_fmt", "yuv420p", str(out)]
        if subprocess.run(cmd).returncode != 0 or not out.exists():
            return None
        return out
    except Exception as e:  # noqa: BLE001
        print(f"AI clip {src} not usable: {e}")
        return None


def load_clips(scenes, starts, total, out_dir, category=None):
    """Real footage for scenes with "video" / "video_query" (see footage.py). A scene without a
    usable clip falls back to its photo (if it has one) or the plain background."""
    clips, credits, used = [], [], set()
    vis, ends = [0.0] + starts[1:], starts[1:] + [total]
    for i, sc in enumerate(scenes):
        if sc.get("video_file"):                                     # moving AI clip (kaggle_visuals.py)
            path = ai_clip(sc["video_file"], ends[i] - vis[i] + 0.4, Path(out_dir) / "clips")
            if path:
                import footage
                clips.append({"clip": footage.Clip(path, rows=BH), "mode": "full"})
                print(f"scene {i}: moving AI clip")
                continue
        want = sc.get("video") or sc.get("video_query")
        if not want or sc.get("three") or sc.get("svg") or i == 0:   # the opening keeps its own world
            clips.append(None)
            continue
        import footage
        got = footage.find(query=sc.get("video_query"), exact=sc.get("video"), dur=ends[i] - vis[i] + 0.4,
                           out_dir=Path(out_dir) / "clips", bw=BW, bh=BH, card_wh=clip_card_wh,
                           category=category, used=used)
        if not got:
            print(f"scene {i}: no usable clip for '{want}', using its photo or the background instead")
            clips.append(None)
            continue
        used.add(got["id"])
        entry = {"clip": footage.Clip(got["path"], rows=BH if got["mode"] == "full" else None), "mode": got["mode"]}
        if got["mode"] == "framed":
            first = footage.Clip(got["path"]).frame(0)
            ch, cw = first.shape[:2]
            pad = 40
            mask = rounded_mask(cw, ch, 34)
            card = np.zeros((ch + 2 * pad, cw + 2 * pad, 4), np.uint8)
            shadow = np.zeros(card.shape[:2], np.uint8)
            shadow[pad + 14:pad + 14 + ch, pad:pad + cw] = mask
            card[..., 3] = (cv2.GaussianBlur(shadow, (0, 0), 16).astype(np.float32) * 0.75).astype(np.uint8)
            card[pad:pad + ch, pad:pad + cw, 3] = np.maximum(card[pad:pad + ch, pad:pad + cw, 3], mask)
            entry.update(card=card, pad=pad, m=(mask[..., None].astype(np.float32) / 255))
        print(f"scene {i}: clip {got['id']} ({got['mode']}{', looped' if got['looped'] else ''})")
        clips.append(entry)
        credits.append(got["credit"])
    return clips, credits


_CLIP_SHADE = {}


def clip_frame(c, ts):
    """(background BW x BH, optional BGRA card) for one moment of a clip scene."""
    global SHADE
    if SHADE is None:
        SHADE = shade_map()
    f = c["clip"].frame(ts)
    if c["mode"] == "full":
        if "full" not in _CLIP_SHADE:
            _CLIP_SHADE["full"] = np.repeat((SHADE * 255).astype(np.uint8), 3, axis=2)
        return cv2.multiply(f, _CLIP_SHADE["full"], scale=1 / 255), None
    if "small" not in _CLIP_SHADE:
        _CLIP_SHADE["small"] = cv2.resize(SHADE, (BW // 4, BH // 4))[..., None] * 0.62
    small = cv2.GaussianBlur(cover_fit(f, BW // 4, BH // 4), (0, 0), 9)
    small = (small.astype(np.float32) * _CLIP_SHADE["small"]).astype(np.uint8)
    bg = cv2.resize(small, (BW, BH), interpolation=cv2.INTER_LINEAR)
    card, pad = c["card"].copy(), c["pad"]
    ch, cw = f.shape[:2]
    card[pad:pad + ch, pad:pad + cw, :3] = (f * c["m"]).astype(np.uint8)
    return bg, card


def render(script_path, out_dir, crf=18):
    script = json.loads(Path(script_path).read_text(encoding="utf-8"))
    sid = script["id"]
    lc = LANGS[script.get("lang", "en")]
    scenes = script["scenes"]
    import qa
    qa.reset()
    _CALLOUT_FITS.clear()
    global CLEAN
    try:
        config = json.loads((ROOT / "config.json").read_text())
    except (OSError, ValueError):
        config = {}
    CLEAN = bool(config.get("clean_layout", False))
    seed = int(hashlib.sha1(sid.encode()).hexdigest()[:8], 16)
    theme = THEMES[script["theme"] % len(THEMES)] if "theme" in script else THEMES[seed % len(THEMES)]
    accent = hex2rgb(theme[2])
    out_dir = Path(out_dir)
    work = out_dir / f"{sid}.work"
    work.mkdir(parents=True, exist_ok=True)
    try:
        cfg = json.loads((ROOT / "config.json").read_text())
    except Exception:  # noqa: BLE001
        cfg = {}
    handle = cfg.get("handle") or None
    lang = script.get("lang", "en")
    from common import posted_records
    from common import turn_count
    global SOLEMN
    SOLEMN = bool(script.get("solemn"))
    follow = follow_line(lang, turn_count(), cfg) if handle and not SOLEMN else None   # no follow ask on a tragedy
    # 23 Dec 2026: these reels also go to YouTube, so their line has to work on both
    if follow and lang in ("hi", "hinglish") and str(script.get("post_at", ""))[11:16] in (cfg.get("youtube_slots") or []):
        follow = BOTH_FOLLOW[lang]
    # 24 Dec 2026: a reel can name its own reason to follow (the next reel's topic): "follow": {"show": "...", "say": "..."}
    own = script.get("follow")
    if follow and isinstance(own, dict) and own.get("show") and own.get("say"):
        follow = (own["show"], own["say"])
    scenes = with_spoken_follow(scenes, follow)

    import tts
    from common import posted_records
    voice = tts.pick_video_voice(script.get("lang", "en"), turn_count(), script.get("voice"))
    raw = None
    lang_ = script.get("lang", "en")
    who = script.get("gemini_voice") or (tts.GEMINI_REEL_VOICES[turn_count() % len(tts.GEMINI_REEL_VOICES)]
                                         if cfg.get("gemini_voice") and not script.get("voice") else None)
    if all(sc.get("voice_file") and (ROOT / sc["voice_file"]).exists() for sc in scenes):
        # ready-made voice (VoxCPM, see voxcpm_reel.py): one wav per scene
        raw = []
        for sc in scenes:
            a, sr = sf.read(ROOT / sc["voice_file"], dtype="float32")
            raw.append(trim(np.asarray(tts._to_sr(a, sr), dtype=np.float32)))
        VOICE_USED.extend(["file"] * len(raw))
        SPOKEN.extend(sc["say"] for sc in scenes)
    if raw is None and who and lang_ in ("hi", "hinglish"):
        try:
            raw, said = tts.gemini_reel(scenes, lang_, who, script.get("pronounce"))
            raw = [trim(np.asarray(a, dtype=np.float32)) for a in raw]
            VOICE_USED.extend(["gemini"] * len(raw))
            SPOKEN.extend(said)
        except Exception as e:  # noqa: BLE001
            raw = None
            print(f"gemini voice failed, using the usual voice: {str(e)[:300]}")
    if raw is None:
        raw = synth_voice(scenes, lc, lang_, script.get("pronounce"), voice)
    clips = [polish_voice(c) for c in raw]
    # performance contour: hooks and quick lists a little louder, the key fact a little softer
    energy = {"fast": 1.19, "slow": 0.84}
    clips = [c * energy.get(sc.get("pace"), 1.0) for c, sc in zip(clips, scenes)]
    asr = None
    if os.environ.get("ASR_CHECK") == "1":
        try:
            from asr_check import check
            asr = check(clips, scenes, script.get("lang", "en"), SPOKEN[-len(scenes):])
            asr = retake_unclear(asr, clips, scenes, lc, script.get("lang", "en"), script.get("pronounce"),
                                 lambda c, sc: polish_voice(c) * energy.get(sc.get("pace"), 1.0))
            worst = min((r.get("match", 1) for r in asr or []), default=1)
            expressive = VOICE_USED and VOICE_USED[-1] == "azure" and "MAI-Voice" in (tts.AZURE_VOICE or "")
            if worst < 0.85 and VOICE_USED and (VOICE_USED[-1] in RANDOM_VOICES + ("gemini",) or expressive):
                # still unclear after retakes: redo the whole video with a steady voice (one voice per video).
                # Expressive Arjun -> Azure's standard Madhur; the free voices -> Polly.
                redo = "azure" if expressive or VOICE_USED[-1] == "gemini" else "polly"
                if expressive:
                    tts.AZURE_VOICE = tts.voice_config()["azure"].get("fallback", "hi-IN-MadhurNeural")
                print(f"listen-back still {worst:.0%} after retakes: redoing the video with {tts.AZURE_VOICE if expressive else redo}")
                del VOICE_USED[-len(scenes):], SPOKEN[-len(scenes):]
                clips = [polish_voice(c) * energy.get(sc.get("pace"), 1.0) for c, sc in
                         zip(synth_voice(scenes, lc, script.get("lang", "en"), script.get("pronounce"), redo),
                             scenes)]
                asr = check(clips, scenes, script.get("lang", "en"), SPOKEN[-len(scenes):])
            for r in asr or []:              # the voice kept going after its last word (babble): cut it off there
                i = r.get("scene", 0)
                if r.get("tail_cut") and i < len(clips) and r["tail_cut"] * SR < len(clips[i]):
                    k, f = int(r["tail_cut"] * SR), int(0.06 * SR)
                    c = clips[i][:k].copy()
                    c[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
                    print(f"scene {i}: cut {len(clips[i]) / SR - r['tail_cut']:.1f} s of sound after the last word")
                    clips[i] = c
                    try:
                        import qa
                        qa.note_layout(f"scene {i + 1}: cut babble after the last word")
                    except Exception:  # noqa: BLE001
                        pass
        except Exception as e:  # noqa: BLE001
            print(f"listen-back check skipped: {e}")
    mix, starts, total, loud = build_audio(clips, seed, script.get("category"), scenes, out_dir)
    sf.write(work / "audio.wav", mix, SR)
    build_ass(scenes, clips, starts, total, lc, accent, work / "caps.ass")

    src_idx, cont = [], []
    for i, sc in enumerate(scenes):
        ref = sc.get("same_as")
        if sc.get("svg"):
            src_idx.append(i)
            cont.append(False)
        elif ref is not None and 0 <= int(ref) < i and src_idx[int(ref)] is not None:
            src_idx.append(src_idx[int(ref)])
            cont.append(i > 0 and src_idx[i - 1] == src_idx[int(ref)])
        else:
            src_idx.append(None)
            cont.append(False)
    cache, svgs, sprites = {}, [], []
    for i, sc in enumerate(scenes):
        if src_idx[i] is None:
            svgs.append(None)
            sprites.append({})
            continue
        ids = tuple(sorted({a["id"] for a in sc.get("anims") or [] if a.get("id")}))
        key = (src_idx[i], ids)
        if key not in cache:
            base_svg = scenes[src_idx[i]]["svg"]
            bg_svg, parts = split_svg(base_svg, set(ids)) if ids else (base_svg, {})
            spr = {k: raster_sprite(v) for k, v in parts.items()}
            cache[key] = (prep_svg(bg_svg), {k: v for k, v in spr.items() if v is not None})
        svgs.append(cache[key][0])
        sprites.append(cache[key][1])
    try:
        mascot_on = json.loads((ROOT / "config.json").read_text()).get("mascot", True) and not CLEAN
    except Exception:  # noqa: BLE001
        mascot_on = True
    mascot_on = script.get("mascot", mascot_on) is not False
    show_m = [bool(sc.get("mascot", i in (0, len(scenes) - 1))) and mascot_on for i, sc in enumerate(scenes)]
    m_states = None
    if any(show_m):
        from mascot import render_states
        m_states = render_states(210)
    if config.get("real_images", True) is False:
        # 18 Dec 2026: the user wants realistic 3D, not real photos or stock footage. Photo and clip scenes
        # fall back to the 3D world (same_as the opening scene), so no scene is left empty.
        has_world = bool(scenes and scenes[0].get("three"))
        fixed = []
        for i, sc in enumerate(scenes):
            sc = {k: v for k, v in sc.items() if k not in ("image", "image_query", "video", "video_query")}
            if i > 0 and has_world and not (sc.get("three") or sc.get("svg") or "same_as" in sc):
                sc["same_as"] = 0
            fixed.append(sc)
        scenes = fixed
    ai_used = 0
    if config.get("ai_visuals") and any(sc.get("visual") for sc in scenes):
        # 18 Dec 2026: realistic 3D-render pictures for each scene, made on Kaggle's free GPU (kaggle_visuals.py).
        # A scene without a picture (Kaggle down, cap reached) keeps the 3D world.
        import kaggle_visuals
        got = kaggle_visuals.make({"scenes": scenes, "look": script.get("look")}, Path(out_dir) / "ai")
        ai_used = len(got)
        need = sum(1 for sc in scenes if sc.get("visual"))
        if config.get("require_ai_visuals", True) and need and len(got) < max(1, need * 0.8):
            # 21 Dec 2026: never post the old 3D-world look in place of the AI visuals (the owner rejected it);
            # a reel with no visuals is not made, and the poster tries again on its next round.
            raise RuntimeError(f"AI visuals missing ({len(got)} of {need} scenes); not making this reel in the old look")
        if got:
            world = next((sc.get("three") for sc in scenes if sc.get("three")), None)
            new = []
            for i, sc in enumerate(scenes):
                if i in got:
                    sc = {k: v for k, v in sc.items()
                          if k not in ("same_as", "three", "svg", "image", "image_query", "video", "video_query", "cut")}
                    sc["image_file"] = str(got[i]["image"])
                    if got[i].get("clip"):
                        sc["video_file"] = str(got[i]["clip"])     # the moving version of the same picture
                new.append(sc)
            for sc in new:                    # a 3D scene whose world-scene now shows a picture gets the world itself
                ref = sc.get("same_as")
                if ref is not None and world and not new[int(ref)].get("three"):
                    sc.pop("same_as", None)
                    sc["three"] = world
            scenes = new
            print(f"ai visuals: {len(got)} of {len(scenes)} scenes use realistic 3D pictures, "
                  f"{sum(1 for v in got.values() if v.get('clip'))} of them moving")
    photos, credits = load_photos(scenes, out_dir)
    clips, clip_credits = load_clips(scenes, starts, total, out_dir, script.get("category"))
    credits += [c for c in clip_credits if c not in credits]
    grad = gradient_bg(theme, seed)
    codes = []
    for i, sc in enumerate(scenes):
        ref = sc.get("same_as")
        if sc.get("three"):
            codes.append(sc["three"])
        elif clips[i] is not None:                                # real footage found: it replaces the 3D shot
            codes.append(None)
        elif ref is not None and 0 <= int(ref) < i and (codes[int(ref)] is not None or scenes[int(ref)].get("three")):
            codes.append(codes[int(ref)] if codes[int(ref)] is not None else scenes[int(ref)]["three"])
            cont[i] = cont[i] or (i > 0 and codes[i - 1] is codes[int(ref)] and not sc.get("cut"))
        else:
            codes.append(None)
    modes = ["3d" if codes[i] is not None else "svg" if svgs[i] is not None else
             clips[i]["mode"] if clips[i] is not None else
             ("none" if p is None else ("framed" if p[1] is not None else "full"))
             for i, p in enumerate(photos)]
    clean = config.get("clean_layout", False)
    if clean:   # 18 Dec 2026: the user found four layers of text cluttered; captions now carry the words
        # A short number, time or date the words say ("big": "5:27 PM") is shown large while it is said:
        # AI pictures can't draw clock hands or dates correctly, so the exact figure comes from the script.
        scenes = [dict(sc, badge=sc.get("badge") if (SOLEMN and i == 0) else None, emoji=None, callouts=None,
                       show=sc.get("show") if i == 0 else (f"*{sc['big'].strip()}*" if sc.get("big") else ""))
                  for i, sc in enumerate(scenes)]
    callouts = [sc.get("callouts") or [] for sc in scenes]
    co_sprites = [[callout_sprite(co, lc, accent) for co in cs] for cs in callouts]
    cams, prev_end = [], (540.0, 960.0, 1.0)
    for i, sc in enumerate(scenes):
        f = sc.get("focus") or {}
        tgt = (float(f.get("x", 540)), float(f.get("y", 960)), max(1.0, float(f.get("zoom", 1.0))))
        start = prev_end if cont[i] else tgt
        cams.append((start, tgt))
        prev_end = (tgt[0], tgt[1], tgt[2] * 1.035)
    cards = [scene_card(sc, lc, accent, modes[i],
                        send_prompt=script.get("send_prompt") if i == len(scenes) - 1 else None,
                        handle=handle if i == len(scenes) - 1 else None,
                        follow=follow[0] if follow and i == len(scenes) - 1 else None)
             for i, sc in enumerate(scenes)]
    label, label_box = top_label(script.get("label", "Explained"), accent, lc)
    mark = brand_mark("Its Ai Abhishek", accent) if clean else None
    count_cards = {}          # 19 Dec 2026: a "big" figure counts up from 0 in its first 0.6 s
    if clean:
        for i, sc in enumerate(scenes):
            sh = sc.get("show") or ""
            m = re.search(r"\d[\d,]*(?:\.\d+)?", sh)
            if i == 0 or not m or any(ch in sh for ch in ":-/"):
                continue
            num = m.group(0)
            dec = len(num.split(".")[1]) if "." in num else 0
            val = float(num.replace(",", ""))
            if (dec == 0 and (val < 10 or 1800 <= val <= 2100)) or val <= 0:
                continue      # small counts and years don't count up
            steps = []
            for k in range(1, 11):
                v = val * ease_out(k / 10)
                txt = f"{v:,.{dec}f}" if "," in num else f"{v:.{dec}f}"
                steps.append(scene_card(dict(sc, show=sh.replace(num, txt, 1)), lc, accent, modes[i]))
            count_cards[i] = steps
    vis_starts = [0.0] + starts[1:]
    ends = starts[1:] + [total]
    white = np.full((H, W, 3), 255, np.uint8)
    accent_bgr = (accent[2], accent[1], accent[0])
    rng = np.random.default_rng(seed)
    kb = [(rng.choice([-1, 1]), rng.uniform(-50, 50), rng.uniform(-40, 40)) for _ in scenes]

    nframes = int(math.ceil(total * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "audio.wav",
           "-vf", ("eq=contrast=1.05:saturation=1.12:brightness=0.02," if clean else "")   # no vignette: keep it bright
           + f"ass=caps.ass:fontsdir={FONTS}:shaping=complex",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-movflags", "+faststart", "-shortest", "video.mp4"]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=work)
    cover_t, cover, si = 0.4, None, 0
    stage, loaded = None, None
    if any(c is not None for c in codes):
        from render3d import Stage
        stage = Stage(int(os.environ.get("R3D_W", 720)), int(os.environ.get("R3D_H", 1280))).__enter__()
        import atexit
        atexit.register(lambda: stage.__exit__(None, None, None))
    for fi in range(nframes):
        t = fi / FPS
        while si + 1 < len(scenes) and t >= vis_starts[si + 1]:
            si += 1
        ts = t - vis_starts[si]
        sd = max(0.5, ends[si] - vis_starts[si])
        prog = min(1.0, ts / sd)
        punch_k = 1 - ease_out(min(1.0, ts / 0.32))
        punch = 1 + 0.08 * punch_k                                       # zoom punch on every cut
        direction, pan_x, pan_y = kb[si]
        to_screen, where = None, None
        if codes[si] is not None:
            if loaded != si:
                stage.load(codes[si], dict(scenes[si].get("params") or {}, start=vis_starts[si],
                                           duration=ends[si] - vis_starts[si]))
                loaded = si
            canvas, anchors = stage.frame(ts)
            zz = 1 if cont[si] else punch
            frame = view(canvas, zz, 0, 0) if zz > 1.001 else canvas
            blend(frame, TOP_SCRIM, 0, 0)
            sx3 = 1080 / stage.w

            def where(co, A=anchors, z=zz, k=sx3):
                a = A.get(co.get("anchor", ""))
                if not a or not a[2]:
                    return None
                return ((a[0] * k - W / 2) * z + W / 2, (a[1] * k - H / 2) * z + H / 2)
        elif svgs[si] is not None:
            (sx, sy, sz), (tx, ty, tz) = cams[si]
            e = ease_out(min(1.0, ts / 0.9))
            fx_, fy_ = sx + (tx - sx) * e, sy + (ty - sy) * e
            zz = (sz + (tz - sz) * e) * (1 + 0.035 * prog) * (1 if cont[si] else punch)
            mx, my = (W - W / zz) / 2, (H - H / zz) / 2
            px = min(max(fx_ - W / 2, -mx), mx)
            py = min(max(fy_ - H / 2, -my), my)
            canvas = svg_frame(svgs[si], t)
            if sprites[si]:
                canvas = canvas.copy()
                for a in scenes[si].get("anims") or []:
                    spr = sprites[si].get(a.get("id"))
                    if spr is None:
                        continue
                    wipe = None
                    if a.get("enter") == "draw":
                        wipe = (ts - float(a.get("from", 0))) / max(0.2, float(a.get("draw_time", 0.8)))
                        wipe = min(1.0, max(0.0, wipe))
                    draw_sprite(canvas, spr, anim_state(a, ts), pivot=a.get("pivot"), wipe=wipe)
            frame = view(canvas, zz, px, py)
            blend(frame, TOP_SCRIM, 0, 0)            # keeps the headline readable on any drawing
            offx, offy = W / 2 + px - W / (2 * zz), H / 2 + py - H / (2 * zz)
            to_screen = (lambda x, y, ox=offx, oy=offy, z=zz: ((x - ox) * z, (y - oy) * z))
            where = (lambda co, f=to_screen: f(co["x"], co["y"]) if "x" in co else None)
        elif clips[si] is not None:                    # real footage: it moves, so only a gentle zoom
            bg, clip_card = clip_frame(clips[si], ts)
            z = 1.0 + 0.04 * smooth(prog)
            out_k = max(0.0, 1 - (ends[si] - t) / 0.16) if si + 1 < len(scenes) else 0.0
            zt = z * punch * (1 + 0.14 * out_k ** 2)
            frame = view(bg, zt, 0, 0)
            amt = max(out_k, (punch_k - 0.6) / 0.4) if clean else 0.0
            if amt > 0.15:                             # zoom blur through the cut, like an editor's transition
                f2 = view(bg, zt * (1 + 0.035 * amt), 0, 0)
                f3 = view(bg, zt * (1 + 0.07 * amt), 0, 0)
                frame = cv2.addWeighted(cv2.addWeighted(frame, 0.5, f2, 0.5, 0), 0.67, f3, 0.33, 0)
            if clip_card is not None:
                s = (1.0 + 0.03 * prog) * (1 + 0.04 * punch_k)
                img = cv2.resize(clip_card, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
                blend(frame, img, int(W / 2 - img.shape[1] / 2), int(PHOTO_CY - img.shape[0] / 2))
        elif photos[si] is not None:
            bg, photo_card = photos[si]
            z = (1.0 + 0.10 * smooth(prog)) if direction > 0 else (1.10 - 0.10 * smooth(prog))
            frame = view(bg, z * punch, pan_x * (prog - 0.5) * 2, pan_y * (prog - 0.5) * 2)
            if photo_card is not None:
                s = (1.0 + 0.045 * prog) * (1 + 0.04 * punch_k)
                img = cv2.resize(photo_card, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
                blend(frame, img, int(W / 2 - img.shape[1] / 2), int(PHOTO_CY - img.shape[0] / 2))
        else:
            z = 1.0 + 0.025 * math.sin(2 * math.pi * t / 19)
            frame = view(grad, z * punch, 40 * math.sin(2 * math.pi * t / 15), 55 * math.cos(2 * math.pi * t / 18))
        if not clean:
            blend(frame, label, label_box[0], label_box[1])
        else:
            blend(frame, CAP_SCRIM, 0, CAP_SCRIM_Y)      # soft dark band so captions read on any picture
            if mark is not None:
                blend(frame, mark, W - mark.shape[1] - 34, 168)

        card, box = cards[si]
        if si in count_cards and ts < 0.6:
            card, box = count_cards[si][min(9, int(ts / 0.06))]
        if si == 0:                                   # hook fully visible from frame 1 (it's the cover)
            alpha, sc_ = 1.0, 1.0 + 0.05 * (1 - ease_out(min(1.0, ts / 0.5)))
        else:
            alpha = min(1.0, ts / 0.12)
            sc_ = 0.84 + 0.16 * ease_out_back(min(1.0, ts / 0.36))
        if si + 1 < len(scenes):
            alpha *= min(1.0, max(0.0, (ends[si] - t) / 0.1))
        img = cv2.resize(card, None, fx=sc_, fy=sc_, interpolation=cv2.INTER_LINEAR) if abs(sc_ - 1) > 0.004 else card
        if show_m[si] and m_states is not None:       # the host talks along with the voice
            lv = loud[min(fi, len(loud) - 1)]
            mouth = 2 if lv > 0.55 else (1 if lv > 0.18 else 0)
            mimg = m_states[(mouth, (t % 3.7) < 0.12)]
            k = 1.0 if (si > 0 and show_m[si - 1]) else min(1.0, ts / 0.4)
            msc = max(0.05, ease_out_back(k))
            if abs(msc - 1) > 0.01:
                mimg = cv2.resize(mimg, None, fx=msc, fy=msc, interpolation=cv2.INTER_LINEAR)
            bob = 7 * math.sin(2 * math.pi * t / 1.3)
            blend(frame, mimg, int(145 - mimg.shape[1] / 2), int(1140 + bob - mimg.shape[0] / 2))
        if modes[si] in ("svg", "3d"):                # headline at the top, picture below
            cy = 300 + card.shape[0] / 2
        elif modes[si] == "framed":                   # headline sits above the framed photo
            cy = max(300 + card.shape[0] / 2, 665 - card.shape[0] / 2)
        else:
            cy = 760 if modes[si] == "full" else 790
        if callouts[si] and where is not None:
            # keep label boxes below the headline block (it is taller in the last scene: follow line + handle)
            floor = cy + card.shape[0] / 2 + 14 if modes[si] in ("svg", "3d", "framed") else 0
            draw_callouts(frame, co_sprites[si], callouts[si], ts, where, accent_bgr,
                          avoid=[(145, 1140, 240, 240)] if show_m[si] else [], floor_y=floor)
        cx = box[0] + card.shape[1] / 2
        blend(frame, img, int(cx - img.shape[1] / 2), int(cy - img.shape[0] / 2), alpha)

        if si > 0 and ts < 0.07 and not cont[si] and not (clean and clips[si] is not None):   # flash on a cut
            frame = cv2.addWeighted(frame, 0.78, white, 0.22, 0)
        cv2.rectangle(frame, (0, 0), (int(W * t / total), 10), accent_bgr, -1)
        if cover is None and t >= cover_t:
            cover = frame.copy()
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if stage is not None:
        try:
            stage.__exit__(None, None, None)
        except Exception:  # noqa: BLE001
            pass
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")

    mp4 = out_dir / f"{sid}.mp4"
    (work / "video.mp4").replace(mp4)
    if cover is not None:
        cv2.imwrite(str(out_dir / f"{sid}.jpg"), cover, [cv2.IMWRITE_JPEG_QUALITY, 90])
    meta = {"id": sid, "duration": round(total, 2), "thumb_offset_ms": int(cover_t * 1000),
            "lang": script.get("lang", "en"), "video": mp4.name, "photo_credits": credits,
            "voice_engine": sorted(set(VOICE_USED)), "listen_back": asr,
            "layouts": modes, "ai_visuals": ai_used}
    try:   # Editor Agent: check the finished video before anything can post it
        meta["qa"] = qa.check(mp4, meta, scenes, starts, total, script.get("lang", "en"),
                              sheet=out_dir / f"{sid}.qa.jpg")
    except Exception as e:  # noqa: BLE001
        meta["qa"] = {"ok": False, "errors": [f"the Editor Agent couldn't check the video: {e}"],
                      "warnings": [], "info": {}}
    q = meta["qa"]
    print(f"editor: {'OK' if q['ok'] else 'NOT OK'} | errors: {q['errors']} | warnings: {q['warnings']} | {q['info']}")
    (out_dir / f"{sid}.meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    return meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--out", default=str(ROOT / "out"))
    a = ap.parse_args()
    print(json.dumps(render(a.script, a.out), ensure_ascii=False))
