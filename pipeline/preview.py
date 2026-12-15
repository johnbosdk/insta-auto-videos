#!/usr/bin/env python3
"""Quick visual check of a script's 3D scenes and drawings (no voice, a few seconds).

    python3 pipeline/preview.py queue/<id>.json

Writes out/<id>-preview.jpg: one row per scene (start, middle, end), with every 3D
anchor marked, and prints any 3D code errors. Open the image to check the scenes.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import ROOT, prep_svg  # noqa: E402

TW = 216


def est_duration(sc):
    words = len((sc.get("say_roman") or sc.get("say") or "").split())
    return max(1.5, words / 2.6 + 0.3)


def label(img, text):
    cv2.putText(img, text, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
    return img


def main(path):
    script = json.loads(Path(path).read_text(encoding="utf-8"))
    scenes = script["scenes"]
    codes = []
    for i, sc in enumerate(scenes):
        ref = sc.get("same_as")
        codes.append(sc.get("three") or (codes[ref] if isinstance(ref, int) and 0 <= ref < i else None))
    stage, errors, rows, start = None, [], [], 0.0
    if any(codes):
        from render3d import Stage
        stage = Stage(540, 960).__enter__()
    try:
        for i, sc in enumerate(scenes):
            d = est_duration(sc)
            tiles = []
            if codes[i]:
                try:
                    stage.load(codes[i], dict(sc.get("params") or {}, start=start, duration=d))
                    for t in (0.2, d / 2, d - 0.2):
                        img, anc = stage.frame(t)
                        for name, (x, y, vis) in anc.items():
                            if vis:
                                cv2.circle(img, (int(x * 2), int(y * 2)), 18, (0, 255, 255), 4)
                                cv2.putText(img, name, (int(x * 2) + 22, int(y * 2)), cv2.FONT_HERSHEY_SIMPLEX,
                                            1.2, (0, 255, 255), 3, cv2.LINE_AA)
                        tiles.append(label(cv2.resize(img, (TW, int(TW * 16 / 9))), f"{i}: t={t:.1f}s"))
                except Exception as e:  # noqa: BLE001
                    errors.append(f"scene {i}: {e}")
            elif sc.get("svg"):
                base = prep_svg(sc["svg"])["base"]
                tiles.append(label(cv2.resize(base, (TW, int(TW * 16 / 9))), f"{i}: drawing"))
            while len(tiles) < 3:
                tiles.append(label(np.full((int(TW * 16 / 9), TW, 3), 30, np.uint8), f"{i}: -"))
            rows.append(np.hstack(tiles))
            start += d
    finally:
        if stage:
            stage.__exit__(None, None, None)
    out = ROOT / "out" / f"{script['id']}-preview.jpg"
    out.parent.mkdir(exist_ok=True)
    sheet = np.vstack(rows)
    cv2.imwrite(str(out), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(f"preview: {out}")
    for e in errors:
        print("ERROR", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
