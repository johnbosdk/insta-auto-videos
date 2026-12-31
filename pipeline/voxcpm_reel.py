"""Make one reel's voice with VoxCPM2 on Kaggle's free GPU, in the fixed voice of assets/voices/<voice>.wav
(a synthetic voice we designed, not a real person). Usage: voxcpm_reel.py reels/<id>.json [C-deep] [s3,s7]
Writes the wavs named by each scene's voice_file, plus report.json next to them."""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

script = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
voice = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else "C-deep"
only = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else None
LINES = [s["say"] for s in script["scenes"]]
if script.get("follow"):
    LINES[-1] = f"{script['follow']['say']} {LINES[-1]}"
files = [s["voice_file"] for s in script["scenes"]]
TODO = {f"s{i}": t for i, t in enumerate(LINES) if not only or f"s{i}" in only}
REF = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/main/assets/voices/{voice}.wav"
KERNEL = r'''
import subprocess, sys, json, urllib.request
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "voxcpm"], check=True)
import soundfile as sf, torch
from voxcpm import VoxCPM
urllib.request.urlretrieve(REF, "/tmp/ref.wav")
m = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)
sr = m.tts_model.sample_rate
for k, text in TODO.items():
    torch.manual_seed(7)
    wav = m.generate(text=text, reference_wav_path="/tmp/ref.wav", cfg_value=2.0, inference_timesteps=10)
    sf.write(f"/kaggle/working/{k}.wav", wav, sr)
del m; torch.cuda.empty_cache()
from transformers import pipeline
asr = pipeline("automatic-speech-recognition", model="openai/whisper-large-v3-turbo", device=0, torch_dtype=torch.float16)
rep = {}
for k, text in TODO.items():
    a, r = sf.read(f"/kaggle/working/{k}.wav", dtype="float32")
    heard = asr({"raw": a, "sampling_rate": r}, generate_kwargs={"language": "hi"}, return_timestamps=True)["text"]
    rep[k] = {"seconds": round(len(a) / sr, 1), "said": text, "heard": heard}
json.dump(rep, open("/kaggle/working/report.json", "w"), ensure_ascii=False, indent=1)
'''

def kaggle(*a):
    r = subprocess.run(["kaggle", *a], capture_output=True, text=True, timeout=600)
    return r.stdout + r.stderr

ref = f"{os.environ['KAGGLE_USERNAME']}/insta-reel-voice"
out = Path("out/voice"); out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as d:
    Path(d, "run.py").write_text(f"REF = {REF!r}\nTODO = {TODO!r}\n" + KERNEL, encoding="utf-8")
    Path(d, "kernel-metadata.json").write_text(json.dumps({"id": ref, "title": "insta-reel-voice", "code_file": "run.py",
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
rep = json.loads((out / "report.json").read_text(encoding="utf-8"))
dest = Path(files[0]).parent
dest.mkdir(parents=True, exist_ok=True)
for k in rep:
    shutil.copy(out / f"{k}.wav", files[int(k[1:])])
old = json.loads((dest / "report.json").read_text(encoding="utf-8")) if (dest / "report.json").exists() else {}
(dest / "report.json").write_text(json.dumps({**old, **rep}, ensure_ascii=False, indent=1), encoding="utf-8")
