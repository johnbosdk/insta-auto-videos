#!/usr/bin/env python3
"""Render one script (queue/*.json) into a vertical Instagram Reel.

Output: out/<id>.mp4, out/<id>.jpg (cover still) and out/<id>.meta.json.
Everything here is free and runs offline: Kokoro voice (open source),
generated background music, fonts bundled under assets/fonts.
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 24000
ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
MODELS = Path(os.environ.get("KOKORO_DIR", ROOT / "models"))
EMOJI_FONTS = [
    "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
    str(FONTS / "NotoColorEmoji.ttf"),
]

LANGS = {
    "en": {
        "voice": "am_michael", "kokoro_lang": "en-us", "speed": 1.05,
        "head_font": "ArchivoBlack-Regular.ttf",
        "cap_font": "Poppins", "cap_size": 116, "chunk_chars": 16,
    },
    "hi": {
        "voice": "hm_omega", "kokoro_lang": "hi", "speed": 1.0,
        "head_font": "NotoSansDevanagari-ExtraBold.ttf",
        "cap_font": "Noto Sans Devanagari", "cap_size": 118, "chunk_chars": 14,
    },
}

# (background top, background bottom, accent, second blob colour)
THEMES = [
    ("#0b1026", "#1d3b8f", "#ffd60a", "#3a86ff"),
    ("#160a2b", "#5b21b6", "#22d3ee", "#c026d3"),
    ("#04241f", "#0f766e", "#fde047", "#14b8a6"),
    ("#240909", "#9a3412", "#fef08a", "#f97316"),
    ("#0a0f1c", "#334155", "#f472b6", "#6366f1"),
    ("#111827", "#065f46", "#a3e635", "#10b981"),
]

LEAD, GAP, TAIL = 0.35, 0.22, 0.7


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ----------------------------------------------------------------- audio

def trim(a, thr=0.012, pad=int(0.04 * SR)):
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx) == 0:
        return a
    return a[max(0, idx[0] - pad): min(len(a), idx[-1] + pad)]


def synth_voice(scenes, lc):
    from kokoro_onnx import Kokoro
    k = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
    clips = []
    for sc in scenes:
        audio, sr = k.create(sc["say"], voice=lc["voice"], speed=lc["speed"],
                             lang=lc["kokoro_lang"])
        assert sr == SR, sr
        clips.append(trim(np.asarray(audio, dtype=np.float32)))
    return clips


def make_music(total, seed):
    """Soft generated pad (Am-F-C-G) so there is never a music licence issue."""
    rng = np.random.default_rng(seed)
    n = int(total * SR)
    t = np.arange(n) / SR
    progs = [[[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]],
             [[50, 53, 57], [46, 50, 53], [53, 57, 60], [48, 52, 55]],
             [[52, 55, 59], [48, 52, 55], [55, 59, 62], [50, 54, 57]]]
    chords = progs[int(rng.integers(len(progs)))]
    seg = 4.0
    out = np.zeros(n, dtype=np.float32)
    for ci in range(int(total / seg) + 1):
        s = int(ci * seg * SR)
        if s >= n:
            break
        e = min(n, int(((ci + 1) * seg + 1.2) * SR))
        tt = t[s:e] - ci * seg
        env = np.minimum(1, tt / 1.4) * np.clip((seg + 1.2 - tt) / 1.4, 0, 1)
        for note in chords[ci % 4]:
            f = 440 * 2 ** ((note - 69) / 12)
            for det in (-0.7, 0.7):
                out[s:e] += (np.sin(2 * np.pi * (f + det) * tt) * env * 0.045).astype(np.float32)
        f0 = 440 * 2 ** ((chords[ci % 4][0] - 12 - 69) / 12)
        out[s:e] += (np.sin(2 * np.pi * f0 * tt) * env * 0.06).astype(np.float32)
    return out


def whoosh(seed):
    rng = np.random.default_rng(seed)
    n = int(0.35 * SR)
    noise = rng.standard_normal(n).astype(np.float32)
    k = np.ones(24, dtype=np.float32) / 24
    noise = np.convolve(noise, k, mode="same")
    tt = np.arange(n) / SR
    env = np.minimum(1, tt / 0.08) * np.exp(-np.maximum(0, tt - 0.08) / 0.09)
    return noise * env * 0.35


def build_audio(clips, seed):
    starts, t = [], LEAD
    for c in clips:
        starts.append(t)
        t += len(c) / SR + GAP
    total = t - GAP + TAIL
    n = int(total * SR)
    voice = np.zeros(n, dtype=np.float32)
    for s, c in zip(starts, clips):
        i = int(s * SR)
        voice[i:i + len(c)] += c[: n - i]
    peak = np.max(np.abs(voice)) or 1.0
    voice *= 0.85 / peak
    music = make_music(total, seed)
    # duck music under the voice
    env = np.convolve(np.abs(voice), np.ones(2400) / 2400, mode="same")
    env = np.clip(env / (np.max(env) or 1) * 3, 0, 1)
    music *= (1 - 0.55 * env)
    fx = np.zeros(n, dtype=np.float32)
    w = whoosh(seed)
    for s in starts[1:]:
        i = max(0, int((s - 0.12) * SR))
        fx[i:i + len(w)] += w[: n - i]
    mix = voice + music * 0.55 + fx
    mix /= max(1.0, np.max(np.abs(mix)) / 0.97)
    return mix, starts, total


# ----------------------------------------------------------------- captions (ASS)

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
    times, t = [], start
    for w, wt in zip(words, weights):
        times.append((w, t))
        t += dur * wt / tot
    return times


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
        "-1,0,0,0,100,100,0,0,1,7,3,2,60,60,540,1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for i, (sc, clip, st) in enumerate(zip(scenes, clips, starts)):
        dur = len(clip) / SR
        scene_end = starts[i + 1] if i + 1 < len(starts) else total
        wt = word_times(sc["say"], st + 0.03, dur - 0.06)
        groups, cur = [], []
        for w, t in wt:
            if cur and len(" ".join(x[0] for x in cur + [(w, t)])) > lc["chunk_chars"]:
                groups.append(cur)
                cur = []
            cur.append((w, t))
            if re.search(r"[,.!?;:।]$", w):
                groups.append(cur)
                cur = []
        if cur:
            groups.append(cur)
        flat_next = [g[0][1] for g in groups[1:]] + [scene_end]
        for g, g_end in zip(groups, flat_next):
            clean = [re.sub(r"[{}\\]", "", re.sub(r"[,.;:]+$", "", w)) for w, _ in g]
            for j, (_, t0) in enumerate(g):
                t1 = g[j + 1][1] if j + 1 < len(g) else g_end
                parts = []
                for k2, word in enumerate(clean):
                    if k2 == j:
                        parts.append(r"{\c" + hl + r"&\fscx112\fscy112}" + word + r"{\r}")
                    else:
                        parts.append(word)
                lines.append(f"Dialogue: 0,{ass_time(t0)},{ass_time(t1)},Cap,,0,0,0,,{' '.join(parts)}")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


# ----------------------------------------------------------------- visuals

def gradient_bg(theme, seed):
    top, bot, accent, blob2 = map(hex2rgb, theme)
    bw, bh = int(W * 1.14), int(H * 1.14)
    yy = np.linspace(0, 1, bh, dtype=np.float32)[:, None, None]
    grad = (np.array(top, np.float32) * (1 - yy) + np.array(bot, np.float32) * yy)
    img = np.repeat(grad, bw, axis=1)
    # soft glowing blobs, drawn at quarter size then upscaled
    rng = np.random.default_rng(seed)
    q = np.zeros((bh // 4, bw // 4, 3), np.float32)
    for col, r in ((accent, 95), (blob2, 120), (blob2, 80)):
        cx, cy = int(rng.uniform(0.1, 0.9) * q.shape[1]), int(rng.uniform(0.1, 0.9) * q.shape[0])
        layer = np.zeros_like(q)
        cv2.circle(layer, (cx, cy), r, tuple(float(c) for c in col), -1, cv2.LINE_AA)
        q += cv2.GaussianBlur(layer, (0, 0), 45) * 0.28
    q = cv2.resize(q, (bw, bh), interpolation=cv2.INTER_CUBIC)
    img = np.clip(img + q, 0, 255).astype(np.uint8)
    # vignette
    vy = np.linspace(-1, 1, bh)[:, None]
    vx = np.linspace(-1, 1, bw)[None, :]
    vig = (1 - 0.45 * np.clip(vx ** 2 * 0.6 + vy ** 2, 0, 1)).astype(np.float32)
    img = (img.astype(np.float32) * vig[:, :, None]).astype(np.uint8)
    return cv2.cvtColor(img, cv2.COLOR_RGB2BGR)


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
            except Exception:
                return None
    return None


def layout_words(text, font_path, max_w, max_lines, start_size):
    tokens = []
    for raw in text.split():
        acc = raw.startswith("*") or raw.endswith("*")
        tokens.append((raw.strip("*"), acc))
    size = start_size
    while size >= 56:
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
        if len(lines) <= max_lines and all(w <= max_w for _, w in lines):
            return f, lines, sp, size
        size -= 6
    return f, lines, sp, size


def scene_card(sc, lc, accent):
    """Big on-screen text + emoji for one scene, as a cropped BGRA array."""
    cw, ch = W, 1000
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    y = 40
    em = sc.get("emoji")
    if em:
        ei = emoji_image(em, 210)
        if ei is not None:
            card.alpha_composite(ei, ((cw - ei.width) // 2, y))
            y += ei.height + 50
    font, lines, sp, size = layout_words(sc["show"], FONTS / lc["head_font"], 900, 4, 112)
    line_h = int(size * 1.22)
    text_layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dt, ds = ImageDraw.Draw(text_layer), ImageDraw.Draw(shadow)
    for words, lw in lines:
        x = (cw - lw) / 2
        for word, acc, ww in words:
            col = accent + (255,) if acc else (255, 255, 255, 255)
            ds.text((x + 6, y + 8), word, font=font, fill=(0, 0, 0, 170))
            dt.text((x, y), word, font=font, fill=col)
            x += ww + sp
        y += line_h
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    card.alpha_composite(shadow)
    card.alpha_composite(text_layer)
    bbox = card.getbbox() or (0, 0, cw, ch)
    card = card.crop(bbox)
    arr = cv2.cvtColor(np.array(card), cv2.COLOR_RGBA2BGRA)
    return arr, bbox


def static_overlay(label, accent):
    """Topic pill near the top (inside Instagram's safe area)."""
    im = Image.new("RGBA", (W, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(str(FONTS / "Poppins-Bold.ttf"), 40)
    label = label.upper()
    tw = f.getlength(label)
    pw, ph = tw + 64, 78
    x0, y0 = (W - pw) / 2, 190
    d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), radius=39, fill=accent + (235,))
    d.text((W / 2, y0 + ph / 2 + 2), label, font=f, fill=(15, 15, 20, 255), anchor="mm")
    bbox = im.getbbox()
    im = im.crop(bbox)
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGBA2BGRA), bbox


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


def ease_out_back(x, s=1.6):
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


# ----------------------------------------------------------------- main

def render(script_path, out_dir, crf=20):
    script = json.loads(Path(script_path).read_text(encoding="utf-8"))
    sid = script["id"]
    lang = script.get("lang", "en")
    lc = LANGS[lang]
    scenes = script["scenes"]
    seed = int(hashlib.sha1(sid.encode()).hexdigest()[:8], 16)
    theme = THEMES[script["theme"] % len(THEMES)] if "theme" in script else THEMES[seed % len(THEMES)]
    accent = hex2rgb(theme[2])

    out_dir = Path(out_dir)
    work = out_dir / f"{sid}.work"
    work.mkdir(parents=True, exist_ok=True)

    clips = synth_voice(scenes, lc)
    mix, starts, total = build_audio(clips, seed)
    sf.write(work / "audio.wav", mix, SR)
    build_ass(scenes, clips, starts, total, lc, accent, work / "caps.ass")

    bg = gradient_bg(theme, seed)
    bh, bw = bg.shape[:2]
    cards = [scene_card(sc, lc, accent) for sc in scenes]
    pill, pill_box = static_overlay(script.get("label", "Explained"), accent)
    card_center_y = 800
    ends = starts[1:] + [total]
    vis_starts = [0.0] + starts[1:]

    nframes = int(math.ceil(total * FPS))
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", "audio.wav",
        "-vf", f"ass=caps.ass:fontsdir={FONTS}:shaping=complex",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-r", str(FPS),
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", "video.mp4",
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=work)
    accent_bgr = (accent[2], accent[1], accent[0])
    cover_t = min(total - 0.1, vis_starts[0] + 1.2)
    cover = None
    si = 0
    for fi in range(nframes):
        t = fi / FPS
        while si + 1 < len(scenes) and t >= vis_starts[si + 1]:
            si += 1
        z = 1.0 + 0.025 * math.sin(2 * math.pi * t / 19)
        ox = (bw - W / z) / 2 + 40 * math.sin(2 * math.pi * t / 15)
        oy = (bh - H / z) / 2 + 55 * math.cos(2 * math.pi * t / 18)
        M = np.float32([[1 / z, 0, ox], [0, 1 / z, oy]])
        frame = cv2.warpAffine(bg, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                               borderMode=cv2.BORDER_REFLECT)
        blend(frame, pill, pill_box[0], pill_box[1])
        card, box = cards[si]
        ts = t - vis_starts[si]
        alpha = min(1.0, ts / 0.22)
        if si + 1 < len(scenes):
            alpha *= min(1.0, max(0.0, (ends[si] - t) / 0.16))
        sc = 0.82 + 0.18 * ease_out_back(min(1.0, ts / 0.42))
        if abs(sc - 1) > 0.004:
            img = cv2.resize(card, None, fx=sc, fy=sc, interpolation=cv2.INTER_LINEAR)
        else:
            img = card
        cx = box[0] + card.shape[1] / 2
        cy = card_center_y
        blend(frame, img, int(cx - img.shape[1] / 2), int(cy - img.shape[0] / 2), alpha)
        # progress bar along the very top
        cv2.rectangle(frame, (0, 0), (int(W * t / total), 12), accent_bgr, -1)
        if cover is None and t >= cover_t:
            cover = frame.copy()
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")

    mp4 = out_dir / f"{sid}.mp4"
    (work / "video.mp4").replace(mp4)
    if cover is not None:
        cv2.imwrite(str(out_dir / f"{sid}.jpg"), cover, [cv2.IMWRITE_JPEG_QUALITY, 90])
    meta = {"id": sid, "duration": round(total, 2), "thumb_offset_ms": int(cover_t * 1000),
            "lang": lang, "video": mp4.name}
    (out_dir / f"{sid}.meta.json").write_text(json.dumps(meta, indent=2))
    return meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--out", default=str(ROOT / "out"))
    args = ap.parse_args()
    print(json.dumps(render(args.script, args.out)))
