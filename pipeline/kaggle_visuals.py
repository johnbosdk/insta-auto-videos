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

STYLE = ("photorealistic cinematic 3D render, dramatic lighting, Unreal Engine 5, Octane render, global illumination, "
         "ultra detailed, sharp focus, 8k, shallow depth of field, rich colours, vertical composition")
# 18 Dec 2026: RealVisXL V5.0 (SG161222, CreativeML Open RAIL++-M like SDXL, commercial use allowed) is much more
# realistic and detailed than SDXL base, at the same speed.
PICTURE_MODEL = "SG161222/RealVisXL_V5.0"
# 20 Dec 2026 (weekly upgrade, on test first): Z-Image-Turbo (Tongyi-MAI, Apache-2.0, commercial use allowed) draws
# what the line says far more faithfully than SDXL (SDXL drew "cables across the gorge" as waterfalls). 6B model,
# 8 steps, no negative prompt. Weights: the official repo's text encoder/VAE + Comfy-Org's bf16 copy of the same
# transformer (Apache-2.0, 12 GB instead of the official 25 GB float32 files). Runs in float16 on the T4 with the
# same overflow clamp ComfyUI uses; if anything fails the kernel falls back to RealVisXL by itself.
# Chosen per reel by "picture_model" in the script, else in config.json ("z-image"); default RealVisXL.
ZIMAGE_BASE = "Tongyi-MAI/Z-Image-Turbo"
ZIMAGE_FILE = ("Comfy-Org/Z-Image-Turbo", "split_files/diffusion_models/z_image_turbo_bf16.safetensors")
NEGATIVE = ("text, letters, words, numbers, caption, watermark, logo, signature, people, person, face, hands, "
            "cartoon, flat illustration, low poly, sketch, blurry, lowres, deformed, ugly, oversaturated, "
            "worst quality, low quality, jpeg artifacts, noise")
SLUG = os.environ.get("KAGGLE_SLUG", "insta-visuals")   # early renders and fallbacks use different kernels
# Hard cap, whatever Kaggle charges (the user's Kaggle limit is $10 a day and $100 a month):
MAX_RUNS_DAY, MAX_RUNS_MONTH, MAX_MIN_PER_RUN = 8, 220, 45   # 4 reels a day + tests + retries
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
# Motion: each picture becomes a ~4 s moving clip with LTX-Video 2B distilled (Lightricks, LTX-Video Open
# Weights License: free for anyone under $10M a year in revenue; videos must be disclosed as AI-made, which the
# caption and Instagram's AI label do).
MOTION = True
VW, VH, NF = 704, 1248, 97            # ~9:16 (both sides divisible by 32), 97 frames = 4 s at 24 fps
# Each clip is then sharpened to 1280x2272 with Real-ESRGAN (realesr-general-x4v3, BSD-3) instead of stretched.
UP_W, UP_H = 1280, 2272
# A clear camera move per scene, taking turns, so every shot visibly moves.
MOVES = ["The camera pushes steadily forward into the scene.",
         "The camera glides smoothly to the right past the subject.",
         "The camera slowly orbits around the subject.",
         "The camera rises upward, revealing more of the scene.",
         "The camera flies forward low over the scene.",
         "The camera slowly pulls back, revealing the wider scene."]
BUDGET_S = 38 * 60                    # no new clip starts after 36 minutes; those scenes keep the still picture
MOTION_STYLE = ("Clear, smooth cinematic motion, natural movement in the scene, photorealistic 3D render, "
                "volumetric light, highly detailed, sharp.")

KERNEL = r"""
import json, os, subprocess, sys, threading, time
T0 = time.time()
os.environ["HF_HOME"] = "/tmp/hf"
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers>=0.34", "transformers>=4.51",
                "accelerate", "safetensors", "sentencepiece", "imageio", "imageio-ffmpeg", "hf_transfer"], check=False)
try:
    import hf_transfer  # noqa: F401
    os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"
except Exception:
    pass
import numpy as np
import torch
from PIL import Image
jobs = json.loads(JOBS)
log = {"errors": [], "clips": {}, "pictures": {}}
def note(*a):
    print(f"[{round(time.time() - T0)} s]", *a, flush=True)
def err(m):
    log["errors"].append(str(m)[:400]); note("ERROR", str(m)[:400])
NG = torch.cuda.device_count()
log["gpu"] = [torch.cuda.get_device_name(i) for i in range(NG)]
note("gpus", log["gpu"])

BASE, TFILES = "Lightricks/LTX-Video-0.9.5", ["ltxv-2b-0.9.6-distilled-04-25.safetensors"]
dl = {"tfiles": []}
def download():
    from huggingface_hub import snapshot_download, hf_hub_download
    try:
        dl["base"] = snapshot_download(BASE, allow_patterns=["model_index.json", "scheduler/*", "tokenizer/*",
                                                             "text_encoder/*", "vae/*", "transformer/config.json"])
        for f in TFILES:
            try:
                dl["tfiles"].append(hf_hub_download("Lightricks/LTX-Video", f))
            except Exception as e:
                err(f"download {f}: {e!r}")
    except Exception as e:
        err(f"download: {e!r}")
    note("video model downloaded")
th = threading.Thread(target=download)
if MOTION:
    th.start()

# 1. the pictures; on two GPUs they are made on the second one while clips use the first
import gc
dev_img = "cuda:1" if (NG > 1 and MOTION) else "cuda:0"
ready = {}
# "evt" is set once the picture model sits on its GPU (or failed): only then does the video model's big text
# encoder load into the same ~29 GB of RAM, so the two never load at once.
pic = {"evt": threading.Event(), "pipe": None, "gen": None}
def free_pictures():
    pic["pipe"], pic["gen"] = None, None
    gc.collect()
    torch.cuda.empty_cache()
def load_sdxl():
    from diffusers import StableDiffusionXLPipeline, AutoencoderKL, DPMSolverMultistepScheduler
    vae = AutoencoderKL.from_pretrained("madebyollin/sdxl-vae-fp16-fix", torch_dtype=torch.float16)
    try:
        sd = StableDiffusionXLPipeline.from_pretrained(PICTURE_MODEL, vae=vae, torch_dtype=torch.float16,
                                                       variant="fp16", use_safetensors=True)
        log["picture_model"] = PICTURE_MODEL
    except Exception as e:
        err(f"picture model {PICTURE_MODEL}: {e!r}")
        sd = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", vae=vae,
                                                       torch_dtype=torch.float16, variant="fp16", use_safetensors=True)
        log["picture_model"] = "stabilityai/stable-diffusion-xl-base-1.0"
    sd.scheduler = DPMSolverMultistepScheduler.from_config(sd.scheduler.config, use_karras_sigmas=True)
    sd = sd.to(dev_img)
    sd.set_progress_bar_config(disable=True)
    pic["pipe"] = sd
    def gen(j):
        g = torch.Generator(dev_img).manual_seed(j["seed"])
        return pic["pipe"](prompt=j["prompt"], negative_prompt=j.get("negative", NEGATIVE), width=W, height=H,
                           num_inference_steps=STEPS, guidance_scale=6.0, generator=g).images[0]
    pic["gen"] = gen
def load_zimage():
    from huggingface_hub import snapshot_download, hf_hub_download
    from diffusers import ZImagePipeline, ZImageTransformer2DModel
    from diffusers.models.transformers import transformer_z_image as zt
    base = snapshot_download(ZIMAGE_BASE, allow_patterns=["model_index.json", "scheduler/*", "tokenizer/*",
                                                          "text_encoder/*", "vae/*", "transformer/config.json"])
    tfile = hf_hub_download(*ZIMAGE_FILE)
    import shutil
    note("picture model downloaded; free disk GB", round(shutil.disk_usage("/tmp").free / 1e9, 1))
    zp = ZImagePipeline.from_pretrained(base, transformer=None, torch_dtype=torch.float16)
    zp.text_encoder.to(dev_img)
    with torch.no_grad():
        embs, _ = zp.encode_prompt(prompt=[j["zprompt"] for j in jobs], device=dev_img,
                                   do_classifier_free_guidance=False)
    if not all(bool(torch.isfinite(e).all()) for e in embs):
        raise RuntimeError("text encoder overflowed in float16")
    sched, vae = zp.scheduler, zp.vae
    del zp
    gc.collect()
    torch.cuda.empty_cache()
    E = {j["name"]: e.to(dev_img, torch.float16) for j, e in zip(jobs, embs)}
    tr = ZImageTransformer2DModel.from_single_file(tfile, config=base, subfolder="transformer",
                                                   torch_dtype=torch.bfloat16)
    tr = tr.to(dev_img, torch.float16)          # the T4 has no bfloat16; cast while moving, little RAM needed
    # float16 overflows in this model without a clamp (the fix ComfyUI ships): inf/nan -> the float16 limit
    def c16(x):
        return torch.nan_to_num(x, nan=0.0, posinf=65504.0, neginf=-65504.0) if (
            torch.is_tensor(x) and x.dtype == torch.float16) else x
    g0 = zt.FeedForward._forward_silu_gating
    zt.FeedForward._forward_silu_gating = lambda s, a, b: c16(g0(s, a, b))
    for m in tr.modules():
        if isinstance(m, zt.ZImageTransformerBlock):
            m.attention.register_forward_hook(lambda mod, i, o: c16(o))
            m.feed_forward.register_forward_hook(lambda mod, i, o: c16(o))
    vae = vae.to(dev_img, torch.float32)        # float32 decode (no float16 VAE overflow), tiled to fit
    vae.enable_tiling()
    zpipe = ZImagePipeline(scheduler=sched, vae=vae, text_encoder=None, tokenizer=None, transformer=tr)
    zpipe.set_progress_bar_config(disable=True)
    pic["pipe"] = zpipe
    log["picture_model"] = ZIMAGE_BASE
    def gen(j):
        g = torch.Generator(dev_img).manual_seed(j["seed"])
        with torch.no_grad():
            return pic["pipe"](prompt_embeds=[E[j["name"]]], width=W, height=H, num_inference_steps=9,
                               guidance_scale=0.0, generator=g).images[0]
    pic["gen"] = gen
    note("picture model loaded", ZIMAGE_BASE)
def load_pictures():
    if ZIMAGE:
        try:
            return load_zimage()
        except Exception as e:
            err(f"z-image: {e!r}; using {PICTURE_MODEL}")
            free_pictures()
    load_sdxl()
def pictures():
    try:
        load_pictures()
    except Exception as e:
        err(f"picture model: {e!r}")
    finally:
        pic["evt"].set()
    for j in jobs:
        try:
            if pic["gen"] is None:
                raise RuntimeError("no picture model")
            img = pic["gen"](j)
            if log.get("picture_model") == ZIMAGE_BASE and float(np.asarray(img).std()) < 4:
                err(f"z-image: blank picture {j['name']}; using {PICTURE_MODEL} from here on")
                free_pictures()
                load_sdxl()
                img = pic["gen"](j)
            p = f"/kaggle/working/{j['name']}.png"
            img.save(p)
            ready[j["name"]] = p
            log["pictures"][j["name"]] = round(time.time() - T0)
            note("picture", j["name"])
        except Exception as e:
            ready[j["name"]] = None
            err(f"picture {j['name']}: {e!r}")
pt = threading.Thread(target=pictures)
pt.start()
if not (NG > 1 and MOTION):
    pt.join()
    free_pictures()

# 2. the motion clips (LTX-Video 2B distilled, image to video)
def clips():
    th.join()
    if not dl.get("base"):
        return
    pic["evt"].wait(timeout=1500)
    from diffusers import LTXConditionPipeline, LTXVideoTransformer3DModel
    from diffusers.pipelines.ltx.pipeline_ltx_condition import LTXVideoCondition
    from transformers import T5EncoderModel, T5TokenizerFast
    import imageio
    base = dl["base"]
    # the text encoder runs on the CPU in bfloat16: T5 overflows in float16 on these GPUs
    torch.set_num_threads(os.cpu_count() or 4)
    tok = T5TokenizerFast.from_pretrained(base, subfolder="tokenizer")
    te = T5EncoderModel.from_pretrained(base, subfolder="text_encoder", torch_dtype=torch.bfloat16)
    embs = {}
    with torch.no_grad():
        for j in jobs:
            t = tok(j["motion"], padding="max_length", max_length=128, truncation=True,
                    add_special_tokens=True, return_tensors="pt")
            embs[j["name"]] = (te(t.input_ids, attention_mask=t.attention_mask)[0], t.attention_mask)
    del te
    import gc; gc.collect()
    note("motion prompts ready")
    DT, dev, tr = torch.float16, "cuda:0", None
    for f in dl["tfiles"]:
        try:
            tr = LTXVideoTransformer3DModel.from_single_file(f, torch_dtype=DT)
            log["video_model"] = os.path.basename(f)
            break
        except Exception as e:
            err(f"transformer {os.path.basename(f)}: {e!r}")
    if tr is None:
        return
    pipe = LTXConditionPipeline.from_pretrained(base, transformer=tr, text_encoder=None, tokenizer=None, torch_dtype=DT)
    pipe.to(dev)
    pipe.vae.enable_tiling()
    pipe.set_progress_bar_config(disable=True)
    note("video model loaded")
    up = None
    try:
        import torch.nn as nn
        import torch.nn.functional as F
        import urllib.request
        class SRVGG(nn.Module):   # Real-ESRGAN's compact model (realesr-general-x4v3), BSD-3-Clause
            def __init__(s, nf=64, nc=32, scale=4):
                super().__init__()
                s.scale = scale
                s.body = nn.ModuleList([nn.Conv2d(3, nf, 3, 1, 1), nn.PReLU(num_parameters=nf)])
                for _ in range(nc):
                    s.body.append(nn.Conv2d(nf, nf, 3, 1, 1))
                    s.body.append(nn.PReLU(num_parameters=nf))
                s.body.append(nn.Conv2d(nf, 3 * scale * scale, 3, 1, 1))
                s.ups = nn.PixelShuffle(scale)
            def forward(s, x):
                o = x
                for m in s.body:
                    o = m(o)
                return s.ups(o) + F.interpolate(x, scale_factor=s.scale, mode="nearest")
        wp = "/tmp/realesr-general-x4v3.pth"
        urllib.request.urlretrieve("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth", wp)
        sdict = torch.load(wp, map_location="cpu")
        up = SRVGG()
        up.load_state_dict(sdict.get("params_ema") or sdict.get("params") or sdict)
        up = up.half().to(dev).eval()
        log["upscaler"] = "realesr-general-x4v3"
    except Exception as e:
        up = None
        err(f"upscaler: {e!r}")
    def sharpen(frames):
        if up is None:
            return frames
        outs = []
        with torch.no_grad():
            for k in range(0, len(frames), 2):
                x = torch.from_numpy(frames[k:k + 2]).to(dev).permute(0, 3, 1, 2).half() / 255.0
                y = up(x).clamp(0, 1)
                y = F.interpolate(y.float(), size=(UP_H, UP_W), mode="area")
                outs.append((y.permute(0, 2, 3, 1) * 255).round().byte().cpu().numpy())
        return np.concatenate(outs)
    blank = 0
    for j in jobs:
        if time.time() - T0 > BUDGET:
            err(f"time budget reached before {j['name']}")
            break
        while j["name"] not in ready and pt.is_alive():
            time.sleep(2)
        p = ready.get(j["name"])
        if not p:
            continue
        t = time.time()
        try:
            img = Image.open(p).convert("RGB")
            w0, h0 = img.size
            cw = int(round(h0 * VW / VH))
            x0 = max(0, (w0 - cw) // 2)
            img = img.crop((x0, 0, x0 + cw, h0)).resize((VW, VH), Image.LANCZOS)
            e, m = embs[j["name"]]
            g = torch.Generator(dev).manual_seed(j["seed"])
            fr = pipe(conditions=[LTXVideoCondition(image=img, frame_index=0)],
                      prompt_embeds=e.to(dev, DT), prompt_attention_mask=m.to(dev),
                      width=VW, height=VH, num_frames=NF, frame_rate=24, num_inference_steps=8, guidance_scale=1.0,
                      decode_timestep=0.05, decode_noise_scale=0.025, image_cond_noise_scale=0.0,
                      generator=g, output_type="np").frames[0]
            fr = np.asarray(fr)
            if not np.isfinite(fr).all() or float(fr.std()) < 0.02:
                blank += 1
                err(f"clip {j['name']}: blank frames")
                if blank >= 2 and not log["clips"]:
                    break
                continue
            u8 = (np.clip(fr, 0, 1) * 255).astype(np.uint8)
            try:
                u8 = sharpen(u8)
            except Exception as ex:
                err(f"sharpen {j['name']}: {ex!r}")
            w = imageio.get_writer(f"/kaggle/working/{j['name']}.mp4", fps=24, codec="libx264", quality=8,
                                   macro_block_size=16)
            for f in u8:
                w.append_data(f)
            w.close()
            log["clips"][j["name"]] = round(time.time() - t)
            note("clip", j["name"], round(time.time() - t), "s")
        except Exception as ex:
            err(f"clip {j['name']}: {ex!r}")
            if "out of memory" in repr(ex).lower():
                torch.cuda.empty_cache()
if MOTION:
    try:
        clips()
    except Exception as e:
        err(f"motion: {e!r}")
pt.join()
log["seconds"] = round(time.time() - T0)
json.dump(log, open("/kaggle/working/done.json", "w"))
note("done")
"""


# 19 Dec 2026: the "diorama" look, learned from the reels the user liked best: every line shown as a 3D
# miniature that explains it (cut-away views, size comparisons, glowing gas/air/heat), on one dark studio floor
# with a faint glowing grid, so the channel has one recognisable look. Tiny figures are allowed, never faces.
DIORAMA_STYLE = ("highly detailed 3D miniature diorama, cut-away cross-section view, standing on a dark matte studio "
                 "floor with a faint glowing cyan grid, plain dark background, glowing teal and orange accent lights, "
                 "soft studio lighting, Octane render, Blender, tilt-shift depth of field, clean 3D infographic look, "
                 "vertical composition, ultra detailed, sharp focus")
DIORAMA_NEGATIVE = ("text, letters, words, numbers, caption, watermark, logo, signature, close-up face, portrait, hands, "
                    "deformed figures, extra limbs, cartoon, flat illustration, low poly, sketch, blurry, lowres, "
                    "deformed, ugly, oversaturated, worst quality, low quality, jpeg artifacts, noise, map, country outline")
DIORAMA_MOTION = ("The miniature scene comes alive: glowing particles drift, lights pulse, small parts move. "
                  "Smooth cinematic motion, highly detailed 3D render, sharp.")
# 19 Dec 2026: the dark diorama opened at ~10% brightness and half the viewers swiped away in the first
# seconds (skip rate 44-50% vs 27-38% on the best older reels). Same miniatures, bright and high-key.
BRIGHT_STYLE = ("highly detailed 3D miniature diorama, cut-away cross-section view, standing on a light grey studio floor "
                "with a subtle glowing cyan grid, bright soft studio lighting, high-key lighting, clean light blue-grey "
                "gradient background, vivid saturated colours, glowing teal and orange accents, Octane render, Blender, "
                "tilt-shift depth of field, clean 3D infographic look, vertical composition, ultra detailed, sharp focus")
BRIGHT_NEGATIVE = DIORAMA_NEGATIVE + ", dark, underexposed, gloomy, low light, black background, night"
LOOKS = {"cinematic": (STYLE, NEGATIVE, MOTION_STYLE), "diorama": (DIORAMA_STYLE, DIORAMA_NEGATIVE, DIORAMA_MOTION),
         "diorama_bright": (BRIGHT_STYLE, BRIGHT_NEGATIVE, DIORAMA_MOTION)}


def look_of(script):
    name = script.get("look")
    if not name:
        try:
            name = json.loads((Path(__file__).resolve().parent.parent / "config.json").read_text()).get("visual_look")
        except (OSError, ValueError):
            name = None
    return name if name in LOOKS else "cinematic"


def zimage_on(script):
    """True when this reel's pictures use Z-Image-Turbo ("picture_model": "z-image" in the script or config)."""
    name = script.get("picture_model")
    if not name:
        try:
            name = json.loads((Path(__file__).resolve().parent.parent / "config.json").read_text()).get("picture_model")
        except (OSError, ValueError):
            name = None
    return name == "z-image"


# Z-Image has no negative prompt, so what SDXL's negative prompt kept out is asked for in words instead.
ZIMAGE_RULES = ("Any people are tiny miniature figures seen from a distance, no close-up faces. "
                "No text, letters, numbers, labels, logos or maps anywhere in the image.")


def jobs_for(script):
    """One picture per scene that describes its visual."""
    style, negative, motion = LOOKS[look_of(script)]
    zstyle = style.replace("clean 3D infographic look", "clean 3D explainer look")
    out = []
    for i, sc in enumerate(script.get("scenes", [])):
        desc = (sc.get("visual") or "").strip()
        if desc:
            out.append({"name": f"scene{i:02d}", "scene": i, "seed": 1000 + i * 7,
                        "prompt": f"{desc}, {style}", "negative": negative,
                        "zprompt": f"{desc.rstrip('.')}. {zstyle}. {ZIMAGE_RULES}",
                        "motion": f"{desc}. {MOVES[i % len(MOVES)]} {motion}"})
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


def make(script, out_dir, wait_min=45):
    """Returns {scene index: {"image": png, "clip": mp4 or None}}; {} if anything fails (the 3D world is used).
    The same scenes in the same folder are not made twice (an Editor remake reuses them)."""
    user = os.environ.get("KAGGLE_USERNAME")
    if not user or not os.environ.get("KAGGLE_KEY"):
        print("ai visuals: no Kaggle key, using the 3D world")
        return {}
    jobs = jobs_for(script)
    if not jobs:
        return {}
    out_dir = Path(out_dir)
    zimage = zimage_on(script)
    key = json.dumps([jobs, MOTION, VW, VH, NF, UP_W, ZIMAGE_BASE if zimage else PICTURE_MODEL], sort_keys=True)
    if (out_dir / "jobs.json").exists() and (out_dir / "jobs.json").read_text() == key:
        got = _collect(jobs, out_dir)
        if got:
            print(f"ai visuals: reusing the {len(got)} pictures made earlier")
            return got
    u = _usage()
    if u["runs_day"] >= MAX_RUNS_DAY or u["runs_month"] >= MAX_RUNS_MONTH:
        print(f"ai visuals: cap reached ({u['runs_day']} runs today, {u['runs_month']} this month), using the 3D world")
        return {}
    wait_min = min(wait_min, MAX_MIN_PER_RUN)
    out_dir.mkdir(parents=True, exist_ok=True)
    ref = f"{user}/{SLUG}"
    with tempfile.TemporaryDirectory() as d:
        code = (f"JOBS = {json.dumps(json.dumps(jobs))}\nNEGATIVE = {json.dumps(NEGATIVE)}\n"
                f"W, H, STEPS = {WIDTH}, {HEIGHT}, {STEPS}\nMOTION = {MOTION}\nPICTURE_MODEL = {json.dumps(PICTURE_MODEL)}\n"
                f"ZIMAGE = {zimage}\nZIMAGE_BASE = {json.dumps(ZIMAGE_BASE)}\nZIMAGE_FILE = {json.dumps(list(ZIMAGE_FILE))}\n"
                f"VW, VH, NF, BUDGET = {VW}, {VH}, {NF}, {BUDGET_S}\nUP_W, UP_H = {UP_W}, {UP_H}\n" + KERNEL)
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
    try:
        done = json.loads((out_dir / "done.json").read_text())
        print("ai visuals: kaggle report:", json.dumps({k: done.get(k) for k in
              ("gpu", "picture_model", "video_model", "seconds", "pictures", "clips", "errors")},
                                                         ensure_ascii=False)[:1500])
    except (OSError, ValueError):
        pass
    got = _collect(jobs, out_dir)
    (out_dir / "jobs.json").write_text(key)
    print(f"ai visuals: {len(got)} of {len(jobs)} pictures, {sum(1 for v in got.values() if v['clip'])} moving")
    return got


def _collect(jobs, out_dir):
    got = {}
    for j in jobs:
        f = out_dir / f"{j['name']}.png"
        if f.exists() and f.stat().st_size > 50_000:
            c = out_dir / f"{j['name']}.mp4"
            got[j["scene"]] = {"image": f, "clip": c if c.exists() and c.stat().st_size > 30_000 else None}
    return got


if __name__ == "__main__":
    s = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "out/ai"
    print(make(s, out))
