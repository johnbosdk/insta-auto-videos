"""One-off test (31 Dec 2026): the same Hindi lines in VoxCPM2 on Kaggle's free GPU. Posts nothing."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

TEXT = "दिसंबर मतलब दसवाँ। तो ये बारहवाँ महीना कैसे? जवाब है पुराने रोम में। तब वहाँ साल मार्च से शुरू होता था।"
VOICES = {"deep": "A middle-aged Indian man, deep rich voice, calm suspenseful Hindi documentary narrator",
          "excited": "A young Indian man, very excited and energetic, fast, smiling Hindi YouTuber",
          "woman": "A young Indian woman, warm expressive voice, curious Hindi storyteller"}
KERNEL = r'''
import subprocess, sys, time, json
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "voxcpm"], check=True)
import soundfile as sf, torch
from voxcpm import VoxCPM
print("gpu", torch.cuda.get_device_name(0), flush=True)
m = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)
rep = {}
for name, v in VOICES.items():
    t = time.time()
    wav = m.generate(text="(%s)%s" % (v, TEXT), cfg_value=2.0, inference_timesteps=10)
    sr = m.tts_model.sample_rate
    sf.write(f"/kaggle/working/{name}.wav", wav, sr)
    rep[f"{name}"] = {"seconds": round(len(wav) / sr, 1), "made_in": round(time.time() - t, 1)}
del m; torch.cuda.empty_cache()
from transformers import pipeline
asr = pipeline("automatic-speech-recognition", model="openai/whisper-large-v3-turbo", device=0, torch_dtype=torch.float16)
import numpy as np
for k in rep:
    a, sr = sf.read(f"/kaggle/working/{k}.wav", dtype="float32")
    rep[k]["heard"] = asr({"raw": a, "sampling_rate": sr}, generate_kwargs={"language": "hi"}, return_timestamps=True)["text"]
json.dump(rep, open("/kaggle/working/report.json", "w"), ensure_ascii=False, indent=1)
'''

def kaggle(*a):
    r = subprocess.run(["kaggle", *a], capture_output=True, text=True, timeout=600)
    return r.stdout + r.stderr

ref = f"{os.environ['KAGGLE_USERNAME']}/insta-voice-test"
out = Path("out/voice"); out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as d:
    Path(d, "run.py").write_text(f"TEXT = {TEXT!r}\nVOICES = {VOICES!r}\n" + KERNEL, encoding="utf-8")
    Path(d, "kernel-metadata.json").write_text(json.dumps({"id": ref, "title": "insta-voice-test", "code_file": "run.py",
        "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True,
        "machine_shape": "NvidiaTeslaT4", "dataset_sources": [], "competition_sources": [], "kernel_sources": []}))
    print(kaggle("kernels", "push", "-p", d)[-300:])
t0, s = time.time(), ""
time.sleep(30)
while time.time() - t0 < 1500:
    s = kaggle("kernels", "status", ref).lower()
    if any(w in s for w in ("complete", "error", "cancel")):
        break
    time.sleep(30)
else:
    kaggle("kernels", "cancel", ref)
print(s[-200:], round(time.time() - t0), "s")
kaggle("kernels", "output", ref, "-p", str(out))
if not (out / "report.json").exists():
    for f in out.glob("*.log"):
        print(f.read_text(errors="replace")[-2500:])
    sys.exit(1)
print((out / "report.json").read_text(encoding="utf-8"))
