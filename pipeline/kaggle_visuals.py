#!/usr/bin/env python3
"""Realistic 3D-render style pictures for each scene, made on Kaggle's free GPU.

Each scene can carry "visual": a plain English description of what the picture shows ("a gold ring on
black velvet, tiny hallmark stamp visible, macro shot"). This sends every scene's description to a private
Kaggle notebook that runs Stable Diffusion XL (Stability AI, CreativeML Open RAIL++-M licence, commercial
use allowed) on the free GPU, waits for it, and downloads one picture per scene.

Needs the KAGGLE_USERNAME and KAGGLE_KEY secrets (a free Kaggle account with a verified phone number).
Anything that goes wrong returns {} so the video simply falls back to the 3D world.

    python3 pipeline/kaggle_visuals.py samples/x.json --out out/ai     # test: makes the pictures only
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

STYLE = ("photorealistic 3D render, cinematic lighting, Unreal Engine 5, Octane render, global illumination, "
         "highly detailed, sharp focus, shallow depth of field, rich colours, vertical composition")
NEGATIVE = ("text, letters, words, numbers, caption, watermark, logo, signature, people, person, face, hands, "
            "cartoon, flat illustration, low poly, sketch, blurry, lowres, deformed, ugly, oversaturated")
SLUG = "insta-visuals"
# Hard cap, whatever Kaggle charges (the user's Kaggle limit is $10 a day and $100 a month):
MAX_RUNS_DAY, MAX_RUNS_MONTH, MAX_MIN_PER_RUN = 4, 100, 30
USAGE = Path(__file__).resolve().parent.parent / "state" / "kaggle_usage.json"


def _usage():
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    try:
        u = json.loads(USAGE.read_text())
    except (OSError, ValueError):
        u = {}
    day, month = now.strftime("%Y-%m-%d"), now.strftime("%Y-%m")
    if u.get("day") != day:
        u.update(day=day, runs_day=0)
    if u.get("month") != month:
        u.update(month=month, runs_month=0, minutes_month=0)
    return u


def _save_usage(u):
    try:
        USAGE.parent.mkdir(exist_ok=True)
        USAGE.write_text(json.dumps(u, indent=1))
    except OSError:
        pass
WIDTH, HEIGHT, STEPS = 768, 1344, 28

KERNEL = r'''
import json, subprocess, sys, time, os
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "diffusers>=0.30", "accelerate", "safetensors"], check=False)
import torch
from diffusers import StableDiffusionXLPipeline, AutoencoderKL
jobs = json.loads(JOBS)
t0 = time.time()
vae = AutoencoderKL.from_pretrained("madebyollin/sdxl-vae-fp16-fix", torch_dtype=torch.float16)   # fp16 without black images
pipe = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", vae=vae,
                                                 torch_dtype=torch.float16, variant="fp16", use_safetensors=True).to("cuda")
pipe.set_progress_bar_config(disable=True)
print("loaded in", round(time.time() - t0), "s on", torch.cuda.get_device_name(0), flush=True)
for j in jobs:
    t = time.time()
    g = torch.Generator("cuda").manual_seed(j["seed"])
    img = pipe(prompt=j["prompt"], negative_prompt=NEGATIVE, width=W, height=H, num_inference_steps=STEPS,
               guidance_scale=6.0, generator=g).images[0]
    img.save(f"/kaggle/working/{j['name']}.png")
    print("made", j["name"], round(time.time() - t), "s", flush=True)
json.dump({"seconds": round(time.time() - t0), "gpu": torch.cuda.get_device_name(0)}, open("/kaggle/working/done.json", "w"))
'''


def jobs_for(script):
    """One picture per scene that describes its visual."""
    out = []
    for i, sc in enumerate(script.get("scenes", [])):
        desc = (sc.get("visual") or "").strip()
        if desc:
            out.append({"name": f"scene{i:02d}", "scene": i, "seed": 1000 + i * 7,
                        "prompt": f"{desc}, {STYLE}"})
    return out


_ENV = None


def _kaggle(*args, timeout=120):
    """Runs the Kaggle tool. Newer Kaggle tokens go in KAGGLE_API_TOKEN, older keys in KAGGLE_KEY:
    the first call finds out which one this account's key is and keeps using it."""
    global _ENV
    base = dict(os.environ)
    tries = [_ENV] if _ENV else [dict(base, KAGGLE_API_TOKEN=base.get("KAGGLE_KEY", "")),
                                 {k: v for k, v in base.items() if k != "KAGGLE_API_TOKEN"}]
    out = ""
    for env in tries:
        r = subprocess.run(["kaggle", *args], capture_output=True, text=True, timeout=timeout, env=env)
        out = (r.stdout + r.stderr).strip()
        if "Generate New Token" not in out and "401" not in out and "Unauthorized" not in out:
            _ENV = env
            return r.returncode, out
    return 1, out


def make(script, out_dir, wait_min=40):
    """Returns {scene index: picture path}; {} if anything fails (the 3D world is used instead)."""
    user = os.environ.get("KAGGLE_USERNAME")
    if not user or not os.environ.get("KAGGLE_KEY"):
        print("ai visuals: no Kaggle key, using the 3D world")
        return {}
    jobs = jobs_for(script)
    if not jobs:
        return {}
    u = _usage()
    if u["runs_day"] >= MAX_RUNS_DAY or u["runs_month"] >= MAX_RUNS_MONTH:
        print(f"ai visuals: cap reached ({u['runs_day']} runs today, {u['runs_month']} this month), using the 3D world")
        return {}
    wait_min = min(wait_min, MAX_MIN_PER_RUN)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ref = f"{user}/{SLUG}"
    with tempfile.TemporaryDirectory() as d:
        code = (f"JOBS = {json.dumps(json.dumps(jobs))}\nNEGATIVE = {json.dumps(NEGATIVE)}\n"
                f"W, H, STEPS = {WIDTH}, {HEIGHT}, {STEPS}\n" + KERNEL)
        Path(d, "run.py").write_text(code, encoding="utf-8")
        Path(d, "kernel-metadata.json").write_text(json.dumps({
            "id": ref, "title": SLUG, "code_file": "run.py", "language": "python", "kernel_type": "script",
            "is_private": True, "enable_gpu": True, "enable_internet": True,
            "dataset_sources": [], "competition_sources": [], "kernel_sources": []}), encoding="utf-8")
        rc, msg = _kaggle("kernels", "push", "-p", d)
        print("ai visuals: push:", msg[-300:])
        if rc != 0 or "error" in msg.lower():
            return {}
    u["runs_day"] += 1
    u["runs_month"] += 1
    _save_usage(u)
    t0, status = time.time(), ""
    time.sleep(30)
    while time.time() - t0 < wait_min * 60:
        rc, status = _kaggle("kernels", "status", ref)
        s = status.lower()
        if "complete" in s or "error" in s or "cancel" in s:
            break
        time.sleep(30)
    print(f"ai visuals: {status[-160:]} after {round(time.time() - t0)} s")
    if not any(w in status.lower() for w in ("complete", "error", "cancel")):
        _kaggle("kernels", "cancel", ref)                           # never leave a GPU running past the cap
    u["minutes_month"] = round(u.get("minutes_month", 0) + (time.time() - t0) / 60, 1)
    _save_usage(u)
    rc, msg = _kaggle("kernels", "output", ref, "-p", str(out_dir), timeout=600)
    if "complete" not in status.lower():
        log = next(iter(sorted(out_dir.glob("*.log"))), None)
        if log:
            print("ai visuals: kernel log tail:\n" + log.read_text(errors="replace")[-1500:])
        return {}
    got = {}
    for j in jobs:
        f = out_dir / f"{j['name']}.png"
        if f.exists() and f.stat().st_size > 50_000:
            got[j["scene"]] = f
    print(f"ai visuals: {len(got)} of {len(jobs)} pictures")
    return got


if __name__ == "__main__":
    s = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "out/ai"
    print(make(s, out))
