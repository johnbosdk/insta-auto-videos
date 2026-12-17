"""Editor Agent: checks every finished video before it can be posted.

Blocking problems (the video is not posted):
  - letters left out of on-screen text because no font can draw them (emoji are fine to leave out)
  - blank frames, or a file of the wrong size or length
  - music too loud for the voice: speech-band level under 21 dB below the voice
    (the mild beat measures 24-30 dB; the full songs that sounded too loud measured 13-19 dB)
  - a scene whose words the listen-back check still can't hear clearly (under 80%) after retakes
Warnings (posted, but reported): label cards moved or left out to avoid overlaps, a frozen picture,
quiet or clipped sound, unclear single words, and a headline the text reader (OCR) can't read.

render.py fills NOTES while drawing and calls check() at the end; run_due.py refuses to post when
check() reports errors. The report is saved with the video (meta.json and the posted record) and a
contact sheet of every scene is written next to the video.
"""
import difflib
import json
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

import numpy as np

W, H = 1080, 1920
NOTES = {"dropped": [], "layout": [], "audio": {}, "spoken_digits": []}


def reset():
    NOTES["dropped"].clear()
    NOTES["layout"].clear()
    NOTES["audio"].clear()
    NOTES["spoken_digits"].clear()


def is_emoji(ch):
    return unicodedata.category(ch) in ("So", "Sk", "Cs") or ord(ch) >= 0x1F000 or 0x2600 <= ord(ch) <= 0x27BF


def note_dropped(text, chars):
    letters = [c for c in chars if not is_emoji(c)]
    NOTES["dropped"].append({"text": str(text)[:80], "chars": "".join(chars), "letters": "".join(letters)})


def note_layout(msg):
    if msg not in NOTES["layout"]:
        NOTES["layout"].append(msg)


def speech_band_snr(voice, music, sr):
    """How far the music sits below the voice in the speech band (300-3400 Hz) while someone speaks, in dB."""
    import scipy.signal as ss
    n = min(len(voice), len(music))
    v, m = voice[:n], music[:n]
    env = np.convolve(np.abs(v), np.ones(1800) / 1800, mode="same")
    act = env > 0.1 * (env.max() or 1)
    if not act.any():
        return None
    b, a = ss.butter(4, [300, 3400], btype="band", fs=sr)
    vb, mb = ss.lfilter(b, a, v), ss.lfilter(b, a, m)
    return float(20 * np.log10(np.sqrt(np.mean(vb[act] ** 2)) / (np.sqrt(np.mean(mb[act] ** 2)) + 1e-9)))


def _probe(mp4):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                        "-of", "json", str(mp4)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _gray_frames(mp4, fps=2):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", f"fps={fps},scale=108:192,format=gray",
                        "-f", "rawvideo", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, 192, 108).astype(np.float32)


def _audio(mp4, sr=16000):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32)


def _frame(mp4, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.2f}", "-i", str(mp4), "-frames:v", "1",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(H, W, 3)


def _norm(s):
    s = re.sub(r"[*\[\]().,!?;:'\"।…—–-]", " ", str(s)).lower()
    return " ".join(s.split())


def _ocr(img, lang):
    import cv2
    tmp = Path("/tmp/qa_ocr.png")
    cv2.imwrite(str(tmp), img)
    langs = "eng" if lang == "en" else "hin+eng"
    r = subprocess.run(["tesseract", str(tmp), "-", "-l", langs, "--psm", "6"], capture_output=True, text=True)
    return r.stdout


def check(mp4, meta, scenes, starts, total, lang, sheet=None):
    errors, warnings, info = [], [], {}
    mp4 = Path(mp4)
    # 1. the file itself
    try:
        pr = _probe(mp4)
        v = [s for s in pr.get("streams", []) if s.get("codec_type") == "video"]
        a = [s for s in pr.get("streams", []) if s.get("codec_type") == "audio"]
        dur = float(pr.get("format", {}).get("duration", 0))
        info["duration"] = round(dur, 2)
        if not v or (v[0].get("width"), v[0].get("height")) != (W, H):
            errors.append(f"video size is {v[0].get('width')}x{v[0].get('height') if v else '?'}, not {W}x{H}")
        if not a:
            errors.append("the video has no sound")
        if abs(dur - total) > 0.6:
            errors.append(f"video is {dur:.1f} s but the voice track is {total:.1f} s")
    except Exception as e:  # noqa: BLE001
        errors.append(f"can't read the video file: {e}")
        return {"ok": False, "errors": errors, "warnings": warnings, "info": info}

    # 2. pictures: blank or frozen stretches
    g = _gray_frames(mp4)
    std = g.reshape(len(g), -1).std(axis=1)
    blank = std < 4
    run = longest = 0
    for b in blank:
        run = run + 1 if b else 0
        longest = max(longest, run)
    if longest >= 2:
        errors.append(f"blank picture for about {longest / 2:.1f} s")
    diffs = np.abs(np.diff(g, axis=0)).reshape(len(g) - 1, -1).mean(axis=1) if len(g) > 1 else np.array([])
    run = longest = 0
    for d in diffs:
        run = run + 1 if d < 0.3 else 0
        longest = max(longest, run)
    if longest >= 8:
        warnings.append(f"picture doesn't move for about {longest / 2:.1f} s")

    # 3. sound: loudness, silence, clipping, music level against the voice
    au = _audio(mp4)
    try:
        import pyloudnorm as pyln
        info["loudness_lufs"] = round(float(pyln.Meter(16000).integrated_loudness(au.astype(np.float64))), 1)
        if not -20 <= info["loudness_lufs"] <= -10:
            warnings.append(f"overall loudness {info['loudness_lufs']} LUFS (aim -16 to -13)")
    except Exception:  # noqa: BLE001
        pass
    win = 8000
    rms = np.sqrt(np.mean(au[: len(au) // win * win].reshape(-1, win) ** 2, axis=1)) if len(au) >= win else np.array([0])
    if rms.max() < 0.003:
        errors.append("the sound is silent")
    clipped = float(np.mean(np.abs(au) > 0.999))
    if clipped > 0.001:
        warnings.append(f"sound clips in {clipped:.1%} of samples")
    snr = NOTES["audio"].get("music_snr_db")
    if snr is not None:
        info["music_below_voice_db"] = round(snr, 1)
        if snr < 21:
            errors.append(f"background music too loud: only {snr:.1f} dB under the voice (needs 21+)")
        elif snr < 23:
            warnings.append(f"background music fairly loud: {snr:.1f} dB under the voice")

    # 4. the voice: listen-back after retakes
    lb = meta.get("listen_back") or []
    if lb:
        worst = min(r.get("match", 1) for r in lb)
        info["listen_back_worst"] = worst
        if worst < 0.8:
            errors.append(f"a scene is still unclear after retakes ({worst:.0%} heard correctly)")
        words = [w for r in lb for w in (r.get("unclear_words") or [])]
        if words:
            warnings.append("unclear words: " + " ".join(words))

    if NOTES["spoken_digits"]:
        errors.append("digits reached the voice (they'd be read in English): " + " | ".join(NOTES["spoken_digits"][:3]))

    # 5. text: letters no font could draw, and label cards moved or left out
    lost = [d for d in NOTES["dropped"] if d["letters"]]
    if lost:
        errors.append("letters missing from on-screen text: " + "; ".join(f"{d['letters']!r} in {d['text']!r}"
                                                                           for d in lost[:4]))
    emoji = [d for d in NOTES["dropped"] if d["chars"] and not d["letters"]]
    if emoji:
        warnings.append(f"{len(emoji)} emoji left out of on-screen text (no font has them)")
    warnings += NOTES["layout"]

    # 6. look at one frame per scene: contact sheet, and can a text reader read the headline?
    import cv2
    mids = [(s + e) / 2 for s, e in zip(starts, list(starts[1:]) + [total])]
    thumbs, ocr = [], []
    have_ocr = shutil.which("tesseract") is not None
    for i, (sc, t) in enumerate(zip(scenes, mids)):
        try:
            fr = _frame(mp4, t)
        except Exception:  # noqa: BLE001
            continue
        thumbs.append(cv2.resize(fr, (270, 480)))
        if have_ocr and sc.get("show"):
            want = _norm(sc["show"])
            got = _norm(_ocr(fr[150:900], lang))
            score = max((difflib.SequenceMatcher(None, want, got[k:k + len(want) + 10]).ratio()
                         for k in range(0, max(1, len(got) - len(want) + 1), 3)), default=0) if got else 0
            ocr.append(round(score, 2))
            if score < 0.35:
                warnings.append(f"scene {i}: the text reader couldn't read the headline well ({score:.0%})")
    if ocr:
        info["headline_read"] = ocr
    if thumbs and sheet:
        rows = [np.hstack(thumbs[k:k + 6] + [np.zeros_like(thumbs[0])] * (6 - len(thumbs[k:k + 6])))
                for k in range(0, len(thumbs), 6)]
        cv2.imwrite(str(sheet), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
    return {"ok": not errors, "errors": errors, "warnings": warnings, "info": info}
