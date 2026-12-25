"""Long (16:9) videos: one voice, every line listened back, NASA textures drawn by code.

    python pipeline/longform.py long/<id>.json out/long        # voice + check + video + thumbnail
    python pipeline/longform.py long/<id>.json out/long --silent   # picture test, no voice

Stops with an error, and writes no video, if any spoken word is still unclear after retakes.
"""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS, SR = 1920, 1080, 30, 24000
FONTS = ROOT / "assets" / "fonts"
ASSETS = ROOT / "assets" / "long"
YELLOW, WHITE, CYAN = (255, 214, 64), (255, 255, 255), (120, 220, 255)


# ---------------------------------------------------------------- textures and space
def _moon_texture():
    for p in (ASSETS / "moon.tif", ASSETS / "moon.jpg"):
        if p.exists():
            t = cv2.imread(str(p), cv2.IMREAD_COLOR)
            if t is not None:
                return cv2.resize(t, (2048, 1024), interpolation=cv2.INTER_AREA)
    if "--silent" not in sys.argv:
        raise SystemExit("real moon texture missing (assets/long/moon.tif)")
    rng = np.random.default_rng(3)
    n = cv2.resize(rng.integers(60, 200, (64, 128), np.uint8), (2048, 1024), interpolation=cv2.INTER_CUBIC)
    return cv2.cvtColor(n, cv2.COLOR_GRAY2BGR)


def textures():
    earth = cv2.resize(cv2.imread(str(ASSETS / "earth.jpg")), (2048, 1024), interpolation=cv2.INTER_AREA)
    moon = _moon_texture()
    rock = cv2.applyColorMap(cv2.cvtColor(moon, cv2.COLOR_BGR2GRAY), cv2.COLORMAP_HOT)
    return {"earth": earth, "moon": moon, "theia": rock}


def stars():
    rng = np.random.default_rng(7)
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = (22, 10, 6)
    for _ in range(1500):
        x, y = int(rng.integers(0, W)), int(rng.integers(0, H))
        v = int(rng.integers(60, 255))
        cv2.circle(img, (x, y), 1 if rng.random() < 0.97 else 2, (v, v, v), -1, cv2.LINE_AA)
    return img


class Spheres:
    def __init__(self):
        self.tex = textures()
        self.cache = {}

    def _grid(self, r, light):
        key = (r, light)
        if key not in self.cache:
            if len(self.cache) > 40:
                self.cache.clear()
            c = np.arange(-r - 1, r + 2, dtype=np.float32) / r
            x, y = np.meshgrid(c, c)
            d2 = x * x + y * y
            z = np.sqrt(np.clip(1 - d2, 0, 1))
            lon = np.arctan2(x, z) / (2 * np.pi) + 0.5
            lat = np.arcsin(np.clip(y, -1, 1)) / np.pi + 0.5
            lx = np.array(light, np.float32)
            lx /= np.linalg.norm(lx)
            dot = np.clip(x * lx[0] + y * lx[1] + z * lx[2], 0, 1)
            shade = ((0.07 + 1.08 * dot ** 0.8) * 255).clip(0, 255).astype(np.uint8)
            alpha = (np.clip((1 - np.sqrt(d2)) * r + 0.5, 0, 1) * 255).astype(np.uint8)
            self.cache[key] = ((lon * 2048).astype(np.float32), (lat * 1023).astype(np.float32),
                               cv2.cvtColor(shade, cv2.COLOR_GRAY2BGR), alpha)
        return self.cache[key]

    def draw(self, img, name, cx, cy, r, rot=0.0, light=(-0.5, -0.3, 0.8), tint=None):
        r = max(4, int(round(r)))
        u, v, shade, alpha = self._grid(r, tuple(light))
        patch = cv2.remap(self.tex[name], u + float((rot % 1.0) * 2048), v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        patch = cv2.multiply(patch, shade, scale=1 / 255)
        if tint:
            patch = cv2.multiply(patch, np.full_like(patch, tint), scale=1 / 255)
        paste(img, patch, alpha, int(cx) - r - 1, int(cy) - r - 1)


def paste(img, patch, alpha, x, y):
    h, w = alpha.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    a = alpha[y0 - y:y1 - y, x0 - x:x1 - x, None].astype(np.uint16)
    p = patch[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.uint16)
    roi = img[y0:y1, x0:x1]
    roi[:] = ((p * a + roi.astype(np.uint16) * (255 - a)) // 255).astype(np.uint8)


def glow(img, cx, cy, r, color, strength=0.6):
    small = np.zeros((H // 8, W // 8, 3), np.uint8)
    cv2.circle(small, (int(cx) // 8, int(cy) // 8), max(1, int(r) // 8), color, -1, cv2.LINE_AA)
    small = cv2.GaussianBlur(small, (0, 0), max(2, r / 26))
    cv2.addWeighted(img, 1.0, cv2.resize(small, (W, H)), strength, 0, img)


def text_patch(text, size, color, font="ArchivoBlack-Regular.ttf"):
    f = ImageFont.truetype(str(FONTS / font), size)
    l, t, r, b = f.getbbox(text, stroke_width=max(2, size // 16))
    im = Image.new("RGBA", (r - l + 8, b - t + 8))
    ImageDraw.Draw(im).text((4 - l, 4 - t), text, font=f, fill=color + (255,), stroke_width=max(2, size // 16),
                            stroke_fill=(0, 0, 0, 255))
    a = np.asarray(im)
    return a[:, :, 2::-1].copy(), a[:, :, 3].copy()


_TEXT = {}


def text(img, s, cx, cy, size, color=WHITE):
    key = (s, size, color)
    if key not in _TEXT:
        _TEXT[key] = text_patch(s, size, color)
    p, a = _TEXT[key]
    paste(img, p, a, int(cx - a.shape[1] / 2), int(cy - a.shape[0] / 2))


def arrow(img, a, b, color=(64, 214, 255), t=8):
    cv2.arrowedLine(img, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), color, t, cv2.LINE_AA,
                    tipLength=min(0.3, 40 / max(1.0, math.dist(a, b))))


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- shots: t seconds, p = 0..1 of the scene
def shot_hero(img, S, t, p, sc):
    cy = 640 - 200 * ease(p)
    r = 300 + 40 * p
    glow(img, 960, cy, r * 1.15, (120, 190, 230), 0.55)
    S.draw(img, "moon", 960, cy, r, 0.0, (0, 0, 1), tint=(205, 235, 255))
    rng = np.random.default_rng(11)
    x = 0
    while x < W:
        w, h = int(rng.integers(60, 150)), int(rng.integers(90, 290))
        cv2.rectangle(img, (x, H - h), (x + w, H), (18, 12, 10), -1)
        for wx in range(x + 14, x + w - 14, 30):
            for wy in range(H - h + 18, H - 20, 38):
                if rng.random() < 0.28:
                    cv2.rectangle(img, (wx, wy), (wx + 10, wy + 14), (90, 190, 240), -1)
        x += w + 4


def shot_compare(img, S, t, p, sc):
    grow = ease(p * 2.2)
    S.draw(img, "moon", 560, 520, 235, 0.0, (0, 0, 1))
    r = 235 * (1 + 0.14 * grow)
    glow(img, 1360, 520, r * 1.12, (120, 190, 230), 0.5 * grow)
    S.draw(img, "moon", 1360, 520, r, 0.0, (0, 0, 1), tint=(215, 240, 255))
    cv2.circle(img, (1360, 520), 235, (90, 160, 255), 3, cv2.LINE_AA)
    text(img, "SABSE CHHOTA", 560, 850, 52)
    text(img, "SUPERMOON", 1360, 850, 52, YELLOW)


def shot_orbit(img, S, t, p, sc):
    cx, cy, a, b = 960, 560, 700, 330
    cv2.ellipse(img, (cx + 90, cy), (a, b), 0, 0, 360, (130, 110, 90), 3, cv2.LINE_AA)
    S.draw(img, "earth", cx, cy, 170, t * 0.03)
    ang = math.pi * (0.25 + 0.75 * ease(p))           # ends at the closest point (left)
    mx, my = cx + 90 + a * math.cos(ang), cy + b * math.sin(ang)
    S.draw(img, "moon", mx, my, 62, 0.0)
    if p > 0.55:
        arrow(img, (mx + 85, my), (cx - 190, cy))
        text(img, "SABSE PAAS", (mx + cx) / 2 - 10, cy - 70, 46, YELLOW)


def _pair(img, S, t, ex=380, mx=1540, er=200, mr=70):
    S.draw(img, "earth", ex, 560, er, t * 0.03)
    S.draw(img, "moon", mx, 560, mr, 0.0)


def shot_laser(img, S, t, p, sc):
    _pair(img, S, t, mr=110)
    x0, x1 = 590, 1425
    cycle = (t % 2.5) / 2.5
    x = x0 + (x1 - x0) * (cycle * 2 if cycle < 0.5 else 2 - cycle * 2)
    cv2.line(img, (x0, 560), (x1, 560), (40, 60, 90), 2, cv2.LINE_AA)
    cv2.line(img, (int(x) - (60 if cycle < 0.5 else -60), 560), (int(x), 560), (90, 255, 140), 10, cv2.LINE_AA)
    glow(img, x, 560, 34, (90, 255, 140), 0.9)
    cv2.rectangle(img, (1420, 535), (1438, 585), (230, 230, 230), -1)
    text(img, f"{cycle * 2.5:.1f} sec", 960, 660, 76, CYAN)


def shot_recede(img, S, t, p, sc):
    mx = 1260 + 420 * ease(p)
    _pair(img, S, t, mx=mx, mr=105)
    arrow(img, (610, 560), (mx - 135, 560))
    arrow(img, (mx - 135, 560), (610, 560))
    cv2.circle(img, (1260, 560), 105, (110, 110, 110), 2, cv2.LINE_AA)
    text(img, "DOOR... AUR DOOR", (610 + mx - 135) / 2, 490, 48, YELLOW)


def shot_tides(img, S, t, p, sc):
    ang = -0.32 * ease(p * 1.8)                        # the bulge runs ahead of the Moon
    water = img.copy()
    cv2.ellipse(water, (620, 580), (345, 265), math.degrees(ang), 0, 360, (230, 160, 40), -1, cv2.LINE_AA)
    cv2.addWeighted(water, 0.6, img, 0.4, 0, img)
    S.draw(img, "earth", 620, 580, 250, t * 0.09)
    S.draw(img, "moon", 1620, 580, 90, 0.0)
    tip = (620 + 350 * math.cos(ang), 580 + 350 * math.sin(ang))
    cv2.ellipse(img, (620, 580), (300, 300), 0, -120, -60, (64, 214, 255), 7, cv2.LINE_AA)
    arrow(img, (762, 317), (782, 330))
    text(img, "UBHAAR", tip[0] + 110, tip[1] - 40, 40, CYAN)
    if p > 0.45:
        arrow(img, (1590, 480), (1590 - 40, 480 - 200))
        arrow(img, (tip[0] + 40, tip[1] + 10), (1480, 560), (120, 200, 255), 4)
        text(img, "CHAAND KO DHAKKA", 1520, 220, 44, YELLOW)


def shot_day(img, S, t, p, sc):
    a, b = sc.get("hours", [18, 24])
    hours = a + (b - a) * ease(p * 1.3)
    S.draw(img, "earth", 560, 570, 300, t * 0.35 * 24 / hours)
    cv2.circle(img, (1360, 540), 250, (235, 235, 235), 8, cv2.LINE_AA)
    for k in range(12):
        q = k / 12 * 2 * math.pi
        cv2.line(img, (int(1360 + 215 * math.sin(q)), int(540 - 215 * math.cos(q))),
                 (int(1360 + 240 * math.sin(q)), int(540 - 240 * math.cos(q))), (235, 235, 235), 6, cv2.LINE_AA)
    for length, speed, w in ((190, 2.0, 7), (130, 0.17, 13)):
        q = t * speed
        cv2.line(img, (1360, 540), (int(1360 + length * math.sin(q)), int(540 - length * math.cos(q))),
                 (64, 214, 255), w, cv2.LINE_AA)
    text(img, f"1 DIN = {hours:.0f} GHANTE", 1360, 850, 60, YELLOW)


def shot_birth(img, S, t, p, sc):
    ex, ey = 800, 570
    if p < 0.35:                                       # the hit
        q = (p / 0.35) ** 2
        S.draw(img, "earth", ex, ey, 260, t * 0.05)
        S.draw(img, "theia", 1850 - 750 * q, 150 + 290 * q, 120, t * 0.1)
        return
    q = (p - 0.35) / 0.65
    if q < 0.3:
        glow(img, ex + 200, ey - 120, 120 + 900 * q, (60, 160, 255), 1.2 * (1 - q / 0.3))
    S.draw(img, "earth", ex, ey, 260, t * 0.12, tint=(150, 180, 255) if q < 0.5 else None)
    rng = np.random.default_rng(5)
    gather = ease((q - 0.35) / 0.6)
    mx, my = ex + 560 * math.cos(-0.5 + t * 0.1), ey + 220 * math.sin(-0.5 + t * 0.1)
    for _ in range(520):
        ang = rng.random() * 6.28 + t * (0.3 + rng.random() * 0.4)
        rad = 320 + rng.random() * 330 * min(1, q * 4)
        x, y = ex + rad * math.cos(ang), ey + rad * 0.38 * math.sin(ang)
        x, y = x + (mx - x) * gather, y + (my - y) * gather
        if gather < 0.97 and not (math.sin(ang) < 0 and math.hypot(x - ex, y - ey) < 260):
            cv2.circle(img, (int(x), int(y)), int(rng.integers(2, 7)), (80, 160, 235), -1, cv2.LINE_AA)
    if gather > 0.05:
        S.draw(img, "moon", mx, my, 100 * gather, 0.0)


def shot_eclipse(img, S, t, p, sc):
    future = sc.get("future")
    r = 190 if not future else 190 - 34 * ease(p * 1.5)
    glow(img, 960, 540, 300, (60, 150, 255), 1.0)
    cv2.circle(img, (960, 540), 195, (170, 235, 255), -1, cv2.LINE_AA)
    x = 960 + (0 if future else 620 * (1 - ease(p * 1.4)))
    disc = np.zeros((H, W), np.uint8)
    cv2.circle(disc, (int(x), 540), int(r), 255, -1, cv2.LINE_AA)
    img[disc > 127] = (14, 10, 10)
    if future and p > 0.5:
        text(img, "SIRF CHHALLA, POORA GRAHAN NAHI", 960, 830, 52, YELLOW)


def shot_lock(img, S, t, p, sc):
    ang = t * 0.25
    cx, cy = 960, 570
    cv2.ellipse(img, (cx, cy), (640, 300), 0, 0, 360, (110, 100, 90), 3, cv2.LINE_AA)
    S.draw(img, "earth", cx, cy, 220, ang / (2 * math.pi))
    mx, my = cx + 640 * math.cos(ang), cy + 300 * math.sin(ang)
    S.draw(img, "moon", mx, my, 85, -ang / (2 * math.pi))
    cv2.line(img, (cx, cy), (int(mx), int(my)), (64, 214, 255), 3, cv2.LINE_AA)


def shot_question(img, S, t, p, sc):
    glow(img, 1420, 560, 380, (120, 190, 230), 0.45)
    S.draw(img, "moon", 1420, 560, 330 + 25 * p, t * 0.004, (-0.6, -0.2, 0.7))
    for k, line in enumerate(sc.get("lines", [])):
        text(img, line, 560, 450 + 130 * k, 76, YELLOW if k == 0 else WHITE)


def shot_card(img, S, t, p, sc):
    """Any topic: a few big words, appearing one after another."""
    glow(img, 960, 580, 520, (110, 70, 40), 0.7)
    lines = sc.get("lines", [])
    for k, line in enumerate(lines):
        if p * (len(lines) + 1) >= k:
            text(img, line, 960, 590 - 75 * (len(lines) - 1) + 150 * k, 92, YELLOW if k == 0 else WHITE)


def shot_clip(img, S, t, p, sc):
    """Any topic: licensed, muted footage (footage.py); falls back to the card if none was found."""
    clip = sc.get("_clip")
    f = clip.frame(t) if clip else None
    if f is None:
        return shot_card(img, S, t, p, sc)
    h, w = min(H, f.shape[0]), min(W, f.shape[1])
    y, x = (H - h) // 2, (W - w) // 2
    img[y:y + h, x:x + w] = f[:h, :w]


# ---------------------------------------------------------------- Webb telescope diagrams (25 Dec 2026)
GOLD, GOLD_EDGE = (50, 184, 240), (20, 96, 150)


def mirror_cells():
    """Axial positions of the 18 segments: two rings of hexagons around an empty centre."""
    cells = [(q, r) for q in range(-2, 3) for r in range(-2, 3) if 1 <= max(abs(q), abs(r), abs(q + r)) <= 2]
    return sorted(cells, key=lambda c: math.atan2(c[1] + c[0] / 2, c[0] * 0.87))


def hexagon(img, cx, cy, size, fill, edge, t=5):
    pts = np.array([(cx + size * math.cos(k * math.pi / 3), cy + size * math.sin(k * math.pi / 3))
                    for k in range(6)], np.int32)
    cv2.fillConvexPoly(img, pts, fill, cv2.LINE_AA)
    cv2.polylines(img, [pts], True, edge, t, cv2.LINE_AA)


def cell_xy(cx, cy, size, c):
    return cx + size * 1.5 * c[0], cy + size * math.sqrt(3) * (c[1] + c[0] / 2)


def mirror(img, cx, cy, size, shine=0.0):
    for k, c in enumerate(mirror_cells()):
        x, y = cell_xy(cx, cy, size, c)
        v = 0.86 + 0.14 * math.sin(shine * 2.2 + (x - cx + y - cy) / (size * 2.2))
        hexagon(img, x, y, size * 0.97, tuple(int(a * v) for a in GOLD), GOLD_EDGE, max(2, int(size) // 18))


def shot_l2(img, S, t, p, sc):
    ex, ey, moon = 430, 600, 240                      # Moon and Webb distances are to scale (1 : 3.9)
    lx = ex + moon * 3.9
    glow(img, -40, ey, 300, (40, 170, 255), 1.1)
    text(img, "SOORAJ", 120, ey + 200, 40, YELLOW)
    cv2.circle(img, (ex, ey), moon, (130, 120, 110), 2, cv2.LINE_AA)
    S.draw(img, "earth", ex, ey, 62, t * 0.05)
    a = -1.9 + t * 0.12
    S.draw(img, "moon", ex + moon * math.cos(a), ey + moon * math.sin(a), 26, 0.0)
    text(img, "CHAAND: 3.84 LAKH km", ex, ey + moon + 45, 36)
    if p > 0.55:                                       # Hubble hugs the Earth
        h = t * 1.6
        cv2.circle(img, (ex, ey), 70, (255, 220, 120), 2, cv2.LINE_AA)
        cv2.circle(img, (int(ex + 70 * math.cos(h)), int(ey + 70 * math.sin(h))), 8, (255, 230, 150), -1, cv2.LINE_AA)
        text(img, "HUBBLE: ~500 km", ex + 40, ey - 105, 34, CYAN)
    go = ease(p * 1.7)
    wx = ex + 80 + (lx - ex - 80) * go
    cv2.arrowedLine(img, (ex + 80, ey), (int(wx), ey), (64, 214, 255), 6, cv2.LINE_AA, tipLength=0.03)
    if go > 0.98:
        cv2.ellipse(img, (int(lx), ey), (70, 200), 0, 0, 360, (90, 110, 140), 2, cv2.LINE_AA)
        q = t * 0.9
        mirror(img, lx + 70 * math.cos(q), ey + 200 * math.sin(q), 14, t)
        text(img, "WEBB", lx + 190, ey - 40, 56, YELLOW)
        text(img, "15 LAKH km", lx + 190, ey + 30, 44)


def shot_pins(img, S, t, p, sc):
    cols, rows, total = 43, 8, 344
    lit = int(total * ease(p * 2.2))
    split = p > 0.56
    bad = 137
    for i in range(total):
        x = 204 + (i % cols) * 36
        y = 330 + (i // cols) * 62
        if i >= lit:
            cv2.circle(img, (x, y), 9, (70, 60, 55), -1, cv2.LINE_AA)
            continue
        col = (255, 255, 255) if not split else ((64, 214, 255) if i < 275 else (190, 190, 190))
        cv2.circle(img, (x, y), 11, col, -1, cv2.LINE_AA)
    if lit > bad and p > 0.34:
        x, y = 204 + (bad % cols) * 36, 330 + (bad // cols) * 62
        beat = 0.5 + 0.5 * math.sin(t * 7)
        glow(img, x, y, 40 + 30 * beat, (30, 30, 255), 1.4)
        cv2.circle(img, (x, y), int(16 + 6 * beat), (40, 40, 255), -1, cv2.LINE_AA)
    if split:
        text(img, "PEELE: ~80% KHULNE SE JUDE", 960, 850, 56, YELLOW)
    else:
        text(img, f"{lit}", 960, 850, 90)


def shot_align(img, S, t, p, sc):
    mirror(img, 470, 600, 74, t)
    cx, cy = 1360, 600
    join = ease((p - 0.3) / 0.55)
    layer = np.zeros_like(img)
    for k, c in enumerate(mirror_cells()):
        x, y = cell_xy(0, 0, 66, c)
        wob = (1 - join) * 10
        sx = cx + x * (1 - join) + wob * math.sin(t * 2 + k)
        sy = cy + y * (1 - join) + wob * math.cos(t * 1.7 + k * 2)
        cv2.circle(layer, (int(sx), int(sy)), int(11 + 6 * join), (170, 230, 255), -1, cv2.LINE_AA)
    img[:] = cv2.add(img, cv2.add(layer, cv2.GaussianBlur(layer, (0, 0), 9)))
    if join > 0.97:
        glow(img, cx, cy, 90, (150, 220, 255), 1.5)
        for k in range(6):                             # the six long spikes of a Webb star
            a = math.pi / 2 + k * math.pi / 3
            cv2.line(img, (cx, cy), (int(cx + 250 * math.cos(a)), int(cy + 250 * math.sin(a))), (200, 235, 255), 4,
                     cv2.LINE_AA)
        cv2.line(img, (cx - 120, cy), (cx + 120, cy), (200, 235, 255), 3, cv2.LINE_AA)
        cv2.circle(img, (cx, cy), 26, (255, 255, 255), -1, cv2.LINE_AA)
    text(img, "18 SHEESHE", 470, 920, 44)
    text(img, "1 TAARA" if join > 0.97 else "18 TASVEEREIN", 1360, 920, 44, YELLOW)


def shot_hit(img, S, t, p, sc):
    cx, cy, size = 880, 610, 96
    mirror(img, cx, cy, size, t)
    tx, ty = cell_xy(cx, cy, size, (2, -1))            # one outer segment
    tx, ty = tx + 18, ty - 10
    fly = min(1.0, max(0.0, (p - 0.3) / 0.34))
    if 0 < fly < 1:
        x, y = 1900 + (tx - 1900) * fly, 80 + (ty - 80) * fly
        cv2.line(img, (int(x + (1900 - tx) * 0.12), int(y - (ty - 80) * 0.12)), (int(x), int(y)), (200, 220, 255), 5,
                 cv2.LINE_AA)
        cv2.circle(img, (int(x), int(y)), 9, (255, 255, 255), -1, cv2.LINE_AA)
    if fly >= 1:
        since = p - 0.64
        if since < 0.07:
            glow(img, tx, ty, 90 + 2200 * since, (200, 240, 255), 1.8 * (1 - since / 0.07))
        for k in range(3):
            r = int(((t * 0.8 + k / 3) % 1.0) * 120) + 10
            cv2.circle(img, (int(tx), int(ty)), r, (40, 40, 255), 3, cv2.LINE_AA)
        cv2.circle(img, (int(tx), int(ty)), 7, (10, 10, 40), -1, cv2.LINE_AA)
        text(img, "NANHA KAN, TEZ TAKKAR", 1520, 790, 46, YELLOW)


def shot_ask(img, S, t, p, sc):
    glow(img, 1380, 600, 480, (30, 120, 200), 0.6)
    mirror(img, 1380, 600, 100 + 6 * p, t)
    for k, line in enumerate(sc.get("lines", [])):
        if p * 3 >= k * 0.5:
            text(img, line, 500, 360 + 150 * k, 68 if k == 0 else 84, YELLOW if k == 0 else WHITE)


SHOTS = {n[5:]: f for n, f in globals().items() if n.startswith("shot_")}


def picture(S, bg, sc, t, p):
    img = np.roll(bg, -int(t * 4) % W, axis=1).copy()
    SHOTS[sc["shot"]](img, S, t, p, sc)
    if sc.get("tag"):
        text(img, sc["tag"], 960, 95, 66)
    if sc.get("big") and p > 0.18:
        text(img, sc["big"], 960, 190, 56, YELLOW)
    fade = min(1.0, t / 0.3)
    return img if fade >= 1 else cv2.convertScaleAbs(img, alpha=fade)


# ---------------------------------------------------------------- voice
def trim(a):
    loud = np.flatnonzero(np.abs(a) > 0.01)
    return a[max(0, loud[0] - 480):loud[-1] + 2400] if len(loud) else a


def voice(script):
    """One clip per scene. Every word must come back from speech recognition, or we stop."""
    import tts
    from asr_check import check
    scenes, lang, extra = script["scenes"], "hinglish", script.get("pronounce")
    vc = tts.voice_config()
    spoken = [tts.voice_text(s["say"], lang, "azure", extra) for s in scenes]

    def bad(r):
        return bool(r["unclear_words"])

    def cut(c, r):
        if r.get("tail_cut") and r["tail_cut"] * SR < len(c):
            c = c[:int(r["tail_cut"] * SR)].copy()
            c[-1440:] *= np.linspace(1, 0, 1440, dtype=np.float32)
        return c

    tts.AZURE_VOICE = vc["azure"].get("fallback", "hi-IN-MadhurNeural")   # Arjun repeats words in long narration
    clips, report = [], []
    for i, sc in enumerate(scenes):
        for take in range(3):
            c = trim(np.asarray(tts.azure_tts(spoken[i], lang, vc), dtype=np.float32))
            r = check([c], [sc], lang, [spoken[i]])
            if r is None:
                raise SystemExit("speech recognition model did not load: nothing is published unchecked")
            r = r[0]
            if not bad(r):
                break
        r["scene"] = i
        clips.append(cut(c, r))
        report.append(r)
    return clips, report, tts.AZURE_VOICE


def music(total):
    lib = ROOT / "assets" / "music"
    out = np.zeros(int(total * SR) + SR, np.float32)
    at = 0
    for name in ("mystery-1007.mp3", "curious-1000.mp3", "calm-1003.mp3", "curious-1008.mp3", "calm-1011.mp3",
                 "mystery-1007.mp3", "epic-1006.mp3"):
        if at >= len(out):
            break
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(lib / name), "-f", "f32le", "-ac", "1", "-ar",
                              str(SR), "pipe:1"], capture_output=True, check=True).stdout
        m = np.frombuffer(pcm, np.float32)[:int(70 * SR)].copy()
        f = min(SR * 2, len(m) // 2)
        m[:f] *= np.linspace(0, 1, f, dtype=np.float32)
        m[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
        n = min(len(m), len(out) - at)
        out[at:at + n] += m[:n]
        at += n
    return out[:int(total * SR)]


# ---------------------------------------------------------------- captions, thumbnail, video
def stamp(s):
    return f"{int(s // 3600)}:{int(s // 60 % 60):02d}:{s % 60:05.2f}"


def captions(scenes, starts, durs, path):
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, "
            "Shadow, Alignment, MarginL, MarginR, MarginV\n"
            "Style: C,Poppins,56,&H00FFFFFF,&H00000000,&H80000000,1,1,4,1,2,160,160,48\n\n[Events]\n"
            "Format: Layer, Start, End, Style, Text\n")
    lines = []
    for sc, s0, d in zip(scenes, starts, durs):
        words = sc["say_roman"].split()
        chunks, cur = [], []
        for w in words:
            cur.append(w)
            if len(cur) >= 7 or (len(cur) >= 3 and w[-1] in ".?!,…"):
                chunks.append(" ".join(cur))
                cur = []
        if cur:
            chunks.append(" ".join(cur))
        total, at = sum(map(len, chunks)), s0
        for c in chunks:
            n = d * len(c) / total
            lines.append(f"Dialogue: 0,{stamp(at)},{stamp(at + n)},C,{c}")
            at += n
    path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


def thumbnail(S, bg, script, path):
    if script.get("thumb_frame"):                      # a NASA frame drawn large on the right, words on the left
        import nasa_clips
        part = script["thumb_frame"]
        frame = nasa_clips.still(part, part["start"])
        img = bg.copy()
        glow(img, 1420, 560, 520, (30, 110, 190), 0.75)
        moved = cv2.warpAffine(frame, np.float32([[1, 0, 450], [0, 1, 20]]), (W, H))
        dark = (moved.max(axis=2) <= 14).astype(np.uint8)     # black sky = dark area joined to the left edge
        for corner in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)):
            if dark[corner[1], corner[0]] == 1:
                cv2.floodFill(dark, None, corner, 2)
        img[dark != 2] = moved[dark != 2]
        for k, (line, size, color) in enumerate(zip(script["thumb"], (330, 165, 82), (YELLOW, WHITE, CYAN))):
            text(img, line, 530, (300, 610, 840)[k], size, color)
        cv2.imwrite(str(path), cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92])
        return
    img = bg.copy()
    glow(img, 1370, 540, 470, (120, 190, 230), 0.6)
    S.draw(img, "moon", 1370, 540, 430, 0.0, (-0.3, -0.2, 0.9), tint=(200, 232, 255))
    S.draw(img, "earth", 180, 990, 260, 0.62)
    for k, line in enumerate(script["thumb"]):
        text(img, line, 560, 260 + 190 * k, 150, YELLOW if k else WHITE)
    cv2.imwrite(str(path), cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])


def main(script_path, out_dir, silent=False):
    script = json.loads(Path(script_path).read_text(encoding="utf-8"))
    scenes, sid = script["scenes"], script["id"]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    S, bg = Spheres(), stars()
    thumbnail(S, bg, script, out / f"{sid}.jpg")
    if silent:
        clips, report, name = [np.zeros(int(SR * len(s["say"].split()) / 2.4), np.float32) for s in scenes], [], None
    else:
        clips, report, name = voice(script)
        (out / "listen-back.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        left = [(r["scene"], r["unclear_words"], r["heard"]) for r in report if r["unclear_words"]]
        if left:
            for x in left:
                print("STILL UNCLEAR:", x)
            raise SystemExit(f"{len(left)} scene(s) still unclear with {name}: no video made")
    credits = []
    if any(sc["shot"] == "clip" for sc in scenes):
        import footage
        import nasa_clips
        used = []
        for n, (sc, c) in enumerate(zip(scenes, clips)):
            if sc["shot"] != "clip":
                continue
            if sc.get("clips"):                        # exact NASA clips; a missing one stops the render
                dur = len(c) / SR + 0.45 + (0.3 if n == 0 else 0) + (4.0 if n == len(scenes) - 1 else 0)
                sc["_clip"] = footage.Clip(nasa_clips.build(sc["clips"], dur, out / "footage"))
                for part in sc["clips"]:
                    if nasa_clips.credit(part) not in credits:
                        credits.append(nasa_clips.credit(part))
                continue
            got = footage.find(sc["query"], sc.get("exact"), len(c) / SR + 0.6, out / "footage", 1920, 1080,
                               lambda w, h: (min(1600, int(760 * w / h)) // 2 * 2, min(760, int(1600 * h / w)) // 2 * 2),
                               sc.get("category", "space"), used)
            if got:
                used.append(got["id"])
                sc["_clip"] = footage.Clip(got["path"])
                k = got["credit"]
                credits.append(f"{k.get('file')} | {k.get('artist')} | {k.get('license')} | {k.get('page')}")
            else:
                print(f"no footage for '{sc['query']}': showing the card instead")
    gap = int(0.45 * SR)
    starts, durs, at = [], [], 0.3
    for c in clips:
        starts.append(at)
        durs.append(len(c) / SR)
        at += (len(c) + gap) / SR
    total = at + 4.0                                   # room for the end screen
    mix = np.zeros(int(total * SR), np.float32)
    for c, s in zip(clips, starts):
        k = int(s * SR)
        mix[k:k + len(c)] += c
    if not silent:
        mix += 0.07 * music(total)[:len(mix)]
    import soundfile as sf
    sf.write(out / "audio.wav", np.clip(mix, -1, 1), SR)
    captions(scenes, starts, durs, out / "caps.ass")
    video = out / f"{sid}.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "pipe:0", "-i", str(out / "audio.wav"),
           "-vf", f"subtitles={out / 'caps.ass'}:fontsdir={FONTS}",
           "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart",
           "-shortest", str(video)]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    bounds = [0.0] + starts[1:] + [total]
    stills = []
    i, mid = 0, -1
    for n in range(int(total * FPS)):
        t = n / FPS
        while t >= bounds[i + 1] and i < len(scenes) - 1:
            i += 1
        ts = t - bounds[i]
        p = min(1.0, ts / (bounds[i + 1] - bounds[i]))
        img = picture(S, bg, scenes[i], ts, p)
        if p >= 0.7 and mid < i:
            mid = i
            stills.append(cv2.resize(img, (480, 270)))
        enc.stdin.write(img.tobytes())
    enc.stdin.close()
    if enc.wait():
        raise SystemExit("ffmpeg failed")
    while len(stills) % 3:
        stills.append(np.zeros_like(stills[0]))
    cv2.imwrite(str(out / "stills.jpg"), np.vstack([np.hstack(stills[k:k + 3]) for k in range(0, len(stills), 3)]))
    (out / "info.json").write_text(json.dumps({"seconds": total, "voice": name, "starts": starts, "credits": credits}), encoding="utf-8")
    print(f"done: {video} ({total:.0f} s)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--silent" in sys.argv)
