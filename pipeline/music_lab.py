#!/usr/bin/env python3
"""Free music lab: original instrumental background tracks with ACE-Step 1.5 (MIT; its makers say the
music may be used commercially), on GitHub's free computers (no graphics card).

    python pipeline/music_lab.py --count 3            # test: a few tracks + timing
    python pipeline/music_lab.py --count 12 --keep    # library: also copy them into assets/music/

ACE_DIR points at a clone of github.com/ACE-Step/ACE-Step-1.5.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "music-lab"
LIB = ROOT / "assets" / "music"
ACE = Path(os.environ.get("ACE_DIR", "/tmp/ace"))
FONT = ROOT / "assets" / "fonts" / "Poppins-Bold.ttf"
NO_VOCALS = "instrumental only, no vocals, background music for a short explainer video, steady and not distracting"
MOODS = [
    ("curious", "light curious electronic music, soft plucked synths, gentle beat, playful"),
    ("wonder", "cinematic ambient music, soft piano, airy pads, sense of wonder, slow build"),
    ("upbeat", "upbeat modern pop instrumental, bright synths, punchy light drums"),
    ("calm", "calm lo-fi hip hop, warm electric piano, soft vinyl crackle, relaxed beat"),
    ("tech", "minimal techy electronic music, clean arpeggios, subtle pulse, futuristic"),
    ("desi", "modern Indian fusion instrumental, soft tabla groove, sitar phrases, light synth pad"),
    ("epic", "uplifting cinematic music, soft drums, strings, hopeful and bright"),
    ("mystery", "mysterious ambient music, low pulse, glassy bells, gentle tension"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=3)
    ap.add_argument("--seconds", type=int, default=45)
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(ACE))
    from acestep.handler import AceStepHandler
    from acestep.inference import GenerationConfig, GenerationParams, generate_music
    from acestep.llm_inference import LLMHandler

    t0 = time.time()
    dit = AceStepHandler()
    init = dit.initialize_service(project_root=str(ACE), config_path="acestep-v15-turbo", device="cpu")
    print(f"model ready in {time.time() - t0:.0f}s: {str(init)[:200]}")
    llm = LLMHandler()                                     # the planning model stays off (thinking=False)
    rows, made = [], []
    for k in range(a.count):
        mood, caption = MOODS[k % len(MOODS)]
        seed = 1000 + k
        row = {"n": k + 1, "mood": mood, "seed": seed}
        try:
            t1 = time.time()
            params = GenerationParams(caption=f"{caption}, {NO_VOCALS}", instrumental=True, duration=a.seconds,
                                      inference_steps=8, shift=3.0, seed=seed, thinking=False)
            cfg = GenerationConfig(batch_size=1, use_random_seed=False, audio_format="mp3")
            res = generate_music(dit, llm, params, cfg, save_dir=str(OUT))
            if not res.success:
                raise RuntimeError(res.error)
            src = Path(res.audios[0]["path"])
            dst = OUT / f"{mood}-{seed}.mp3"
            src.replace(dst)
            row.update(ok=True, seconds_to_make=round(time.time() - t1), file=dst.name)
            made.append(dst)
        except Exception as e:  # noqa: BLE001
            row.update(ok=False, error=f"{type(e).__name__}: {str(e)[:300]}")
            traceback.print_exc()
        print(json.dumps(row))
        rows.append(row)
    (OUT / "music-lab.json").write_text(json.dumps(rows, indent=1))
    if made:                                               # one listening video: "Track 1", "Track 2", ...
        parts = []
        for i, f in enumerate(made, 1):
            p = OUT / f"part-{i}.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x1e1b4b:s=720x1280:r=25",
                            "-i", str(f), "-t", "20", "-vf",
                            f"drawtext=fontfile={FONT}:text='Track {i}':fontcolor=white:fontsize=120:"
                            "x=(w-text_w)/2:y=(h-text_h)/2", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-ar", "44100", str(p)], check=True)
            parts.append(p)
        (OUT / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(OUT / "list.txt"),
                        "-c", "copy", str(OUT / "music-lab.mp4")], check=True)
        for p in parts:
            p.unlink()
    if a.keep and made:
        LIB.mkdir(parents=True, exist_ok=True)
        for f in made:
            shutil.copy(f, LIB / f.name)
        meta = LIB / "library.json"
        lib = json.loads(meta.read_text()) if meta.exists() else []
        lib += [{"file": r["file"], "mood": r["mood"], "made_with": "ACE-Step 1.5 turbo (MIT)"} for r in rows if r.get("ok")]
        meta.write_text(json.dumps(lib, indent=1))
    print(f"music lab: {len(made)} of {a.count} tracks made")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
