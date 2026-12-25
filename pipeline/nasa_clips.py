"""Scenes that name exact NASA clips: sc["clips"] = [{"url", "start", "end", "zoom", "cx", "cy", ...}].

Only NASA's own media hosts (images.nasa.gov and the Scientific Visualization Studio). The parts are muted,
joined in order to fill the scene, and slowed (up to 2.4x) or sped up (up to 1.3x) to fit; a part that is still
too short holds its last frame."""
import hashlib
import json
import subprocess
from pathlib import Path

import footage

HOSTS = ("https://images-assets.nasa.gov/", "https://assets.science.nasa.gov/content/dam/science/cds/svs/")
W, H, FPS = 1920, 1080, 30


def source(part):
    if not part["url"].startswith(HOSTS):
        raise SystemExit(f"not a NASA media address: {part['url']}")
    return footage._download(part["url"])


def chain(part):
    z = max(1.0, float(part.get("zoom", 1.0)))
    ow, oh = int(W * z) // 2 * 2, int(H * z) // 2 * 2
    x = f"max(0\\,min(iw-{W}\\,iw*{part.get('cx', 0.5)}-{W // 2}))"
    y = f"max(0\\,min(ih-{H}\\,ih*{part.get('cy', 0.5)}-{H // 2}))"
    return f"scale={ow}:{oh}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}:{x}:{y}"


def build(parts, dur, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1((json.dumps(parts, sort_keys=True) + f"{dur:.2f}").encode()).hexdigest()[:12]
    total = sum(p["end"] - p["start"] for p in parts)
    files, left = [], int(round(dur * FPS))
    for i, p in enumerate(parts):
        length = p["end"] - p["start"]
        frames = left if i == len(parts) - 1 else int(round(dur * FPS * length / total))
        left -= frames
        share = frames / FPS
        factor = min(2.4, max(1 / 1.3, share / length))
        out = out_dir / f"nasa-{key}-{i}.mp4"
        vf = (f"{chain(p)},setpts=(PTS-STARTPTS)*{factor:.4f},framerate={FPS},"
              f"tpad=stop_mode=clone:stop_duration={share:.2f},setsar=1")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{p['start']:.2f}", "-t", f"{length:.2f}",
                        "-i", str(source(p)), "-an", "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264",
                        "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", str(out)], check=True)
        files.append(out)
    if len(files) == 1:
        return files[0]
    listing = out_dir / f"nasa-{key}.txt"
    listing.write_text("".join(f"file '{f.name}'\n" for f in files), encoding="utf-8")
    joined = out_dir / f"nasa-{key}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                    str(joined)], check=True)
    return joined


def credit(part):
    return f"{part['title']} | {part['artist']} | NASA media | {part['page']}"


def still(part, t):
    """One frame (for the thumbnail), cropped like the video."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(source(part)), "-frames:v", "1",
                          "-vf", chain(part), "-f", "rawvideo", "-pix_fmt", "bgr24", "pipe:1"],
                         capture_output=True, check=True).stdout
    import numpy as np
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
