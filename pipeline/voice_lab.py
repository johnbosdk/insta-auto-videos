#!/usr/bin/env python3
"""Free voice lab: the same Hindi/Hinglish lines in many voices, scored the same way, so the best one wins.

  python pipeline/voice_lab.py make <group>   make the lines for every voice in a group (each group has its
                                              own install, so each runs in its own server job)
  python pipeline/voice_lab.py judge          score every voice made: listen-back (Whisper), naturalness
                                              (UTMOS, a predicted 1-5 listener score), speed; writes
                                              out/voice-lab.json and a numbered clip out/voice-lab.mp4

Run on GitHub with the "Free voice lab" workflow. Only voices whose licence allows commercial use are here.
"""
import inspect
import json
import re
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tts  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
LAB = OUT / "lab"
SR = 24000
FONT = ROOT / "assets" / "fonts" / "Poppins-Bold.ttf"
LINES = [
    "इतने घने कोहरे में, जब रनवे दिखता ही नहीं… पायलट प्लेन को लैंड कैसे करता है?",
    "ठंड में फ़ोन की बैटरी बची होने पर भी, फ़ोन अचानक बंद क्यों हो जाता है? जवाब छुपा है बैटरी के अंदर।",
    "नाइट मैच में टॉस जीतकर कप्तान अक्सर पहले बॉलिंग क्यों चुनते हैं? वजह है ओस, यानी ड्यू।",
    "हीरा और ग्रेफ़ाइट, दोनों कार्बन हैं। फ़र्क़ बस इतना है कि हीरे में एटम कसकर जुड़े होते हैं।",
]
HINGLISH = {"voice": "hm_omega", "kokoro_lang": "hi", "speed": 1.08}


def resample(audio, sr, to=SR):
    audio = np.asarray(audio, dtype=np.float32).reshape(-1)
    if sr == to:
        return audio
    n = int(len(audio) * to / sr)
    return np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)


# ------------------------------------------------------------------ voices in use today
def polly(text):
    return tts.polly_tts(tts.voice_text(text, "hinglish", "polly"), "hinglish", tts.voice_config()), SR


def kokoro(text):
    return tts.kokoro_tts(tts.voice_text(tts.strip_tags(text), "hinglish", "kokoro"), HINGLISH), SR


_m = {}


def chatterbox_model(kind):
    if kind in _m:
        return _m[kind]
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    if kind == "mtl":
        sig = inspect.signature(ChatterboxMultilingualTTS.from_pretrained)
        kw = {"t3_model": "v3"} if "t3_model" in sig.parameters else {}
        _m[kind] = ChatterboxMultilingualTTS.from_pretrained(device="cpu", **kw)
        return _m[kind]
    # the Hindi-only pack: same model files, Hindi-tuned text model ("hi" keeps the old vocoder, "hi3" uses v3)
    from huggingface_hub import snapshot_download
    src = inspect.getsource(ChatterboxMultilingualTTS.from_local)
    base = Path(snapshot_download("ResembleAI/chatterbox"))
    hi = Path(snapshot_download("ResembleAI/Chatterbox-Multilingual-hi"))
    d = Path(f"/tmp/cb-{kind}")
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    for p in base.iterdir():                     # real copies (the cache holds read-only links)
        if p.is_file():
            shutil.copyfile(p.resolve(), d / p.name)

    def put(src_file, name):
        (d / name).unlink(missing_ok=True)
        shutil.copyfile(src_file.resolve(), d / name)
    for name in re.findall(r"(t3[\w.-]*\.safetensors)", src) or ["t3_mtl23ls_v2.safetensors"]:
        put(hi / "t3_hi.safetensors", name)
    if kind == "hi3" and (hi / "s3gen_v3.pt").exists():
        put(hi / "s3gen_v3.pt", "s3gen.pt")
    put(hi / "grapheme_mtl_merged_expanded_v1.json", "grapheme_mtl_merged_expanded_v1.json")
    import torch
    orig = torch.nn.Module.load_state_dict

    def lenient(self, state_dict, strict=True, *a, **k):   # v3 files leave out two computed buffers
        return orig(self, state_dict, False, *a, **k)
    torch.nn.Module.load_state_dict = lenient
    try:
        _m[kind] = ChatterboxMultilingualTTS.from_local(d, device="cpu")
    finally:
        torch.nn.Module.load_state_dict = orig
    return _m[kind]


def chatterbox(text, kind="mtl"):
    m = chatterbox_model(kind)
    kw = {"language_id": "hi"} if "language_id" in inspect.signature(m.generate).parameters else {}
    wav = m.generate(tts.strip_tags(text), **kw)
    return wav.squeeze().cpu().numpy(), m.sr


# ------------------------------------------------------------------ new candidates
# Svara-TTS v1 (Kenpath, Apache-2.0, built on Llama 3.2): 4-bit OpenVINO build that runs on ordinary processors.
SVARA = "kenpath/svara-tts-v1-openvino-int4"
BOS, SOH, AUDIO, EOH, EOT, SOAI, SOS = 128000, 128259, 156939, 128260, 128009, 128261, 128257
EOS_SPEECH, EOAI, CODE0 = 128258, 128262, 128266


def svara(text, speaker):
    import torch
    if "svara" not in _m:
        from optimum.intel import OVModelForCausalLM
        from snac import SNAC
        from transformers import AutoTokenizer
        _m["svara"] = (OVModelForCausalLM.from_pretrained(SVARA, device="CPU"),
                       AutoTokenizer.from_pretrained(SVARA),
                       SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval())
    model, tok, snac = _m["svara"]
    ids = tok(f"{speaker}: {tts.strip_tags(text)}", add_special_tokens=False).input_ids
    prompt = [BOS, SOH, AUDIO] + ids + [EOH, EOT, SOAI, SOS]
    x = torch.tensor([prompt])
    out = model.generate(input_ids=x, attention_mask=torch.ones_like(x), max_new_tokens=2048, do_sample=True,
                         temperature=0.75, top_p=0.9, repetition_penalty=1.1, eos_token_id=[EOS_SPEECH, EOAI])
    gen = out[0, len(prompt):].tolist()
    codes = []
    for t in gen:
        if t in (EOS_SPEECH, EOAI):
            break
        c = t - CODE0 - (len(codes) % 7) * 4096
        if 0 <= c < 4096:
            codes.append(c)
    codes = codes[: len(codes) // 7 * 7]
    if not codes:
        raise RuntimeError("svara made no sound")
    f = np.array(codes).reshape(-1, 7)
    layers = [torch.tensor(f[:, [0]].reshape(1, -1)), torch.tensor(f[:, [1, 4]].reshape(1, -1)),
              torch.tensor(f[:, [2, 3, 5, 6]].reshape(1, -1))]
    with torch.inference_mode():
        audio = snac.decode(layers)
    return audio.squeeze().numpy(), 24000


# Indic Parler-TTS (AI4Bharat, Apache-2.0): voice chosen and styled by a written description.
PARLER = "ai4bharat/indic-parler-tts"


def parler(text, name):
    import torch
    if "parler" not in _m:
        from parler_tts import ParlerTTSForConditionalGeneration
        from transformers import AutoTokenizer
        model = ParlerTTSForConditionalGeneration.from_pretrained(PARLER).eval()
        _m["parler"] = (model, AutoTokenizer.from_pretrained(PARLER),
                        AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path))
    model, tok, dtok = _m["parler"]
    desc = (f"{name}'s voice is clear and engaging, slightly expressive and animated, at a moderate speed and "
            "pitch. The recording is of very high quality, with the voice sounding clear and very close up.")
    d = dtok(desc, return_tensors="pt")
    p = tok(tts.strip_tags(text), return_tensors="pt")
    with torch.inference_mode():
        g = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask,
                           prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
    return g.cpu().numpy().squeeze(), model.config.sampling_rate


# Pocket TTS Hindi (Saryps Labs, weights CC BY 4.0): copies the sound of a short reference clip. The reference
# here is our own Kokoro voice (Apache-2.0), so no real person's voice is copied.
POCKET = "hf://saryps-labs/pocket-tts-hindi/config.yaml"


def pocket(text):
    if "pocket" not in _m:
        from pocket_tts import TTSModel
        model = TTSModel.load_model(config=POCKET)
        ref = LAB / "pocket-reference.wav"
        line = "नमस्ते दोस्तों! आज हम जानेंगे एक ऐसी बात, जो रोज़ हमारे आस-पास होती है, पर हम कभी ध्यान नहीं देते।"
        sf.write(ref, kokoro(line)[0], SR)
        _m["pocket"] = (model, model.get_state_for_audio_prompt(str(ref)))
    model, state = _m["pocket"]
    audio = model.generate_audio(state, tts.strip_tags(text))
    return audio.detach().cpu().numpy().squeeze(), model.sample_rate


# key: (label, licence, group, maker)
VOICES = {
    "polly": ("Amazon Polly Arjun (in use, paid)", "paid AWS service", "base", polly),
    "kokoro": ("Kokoro (in use)", "Apache-2.0", "base", kokoro),
    "chatterbox": ("Chatterbox Multilingual (in use)", "MIT", "chatterbox", lambda t: chatterbox(t)),
    "chatterbox_hi": ("Chatterbox Hindi (in use)", "MIT", "chatterbox", lambda t: chatterbox(t, "hi")),
    "chatterbox_hi3": ("Chatterbox Hindi v3 (in use)", "MIT", "chatterbox", lambda t: chatterbox(t, "hi3")),
    "svara_f": ("Svara-TTS Hindi female (new)", "Apache-2.0 (built on Llama 3.2)", "svara",
                lambda t: svara(t, "Hindi (Female)")),
    "svara_m": ("Svara-TTS Hindi male (new)", "Apache-2.0 (built on Llama 3.2)", "svara",
                lambda t: svara(t, "Hindi (Male)")),
    "parler_rohit": ("Indic Parler-TTS Rohit (new)", "Apache-2.0", "parler", lambda t: parler(t, "Rohit")),
    "parler_divya": ("Indic Parler-TTS Divya (new)", "Apache-2.0", "parler", lambda t: parler(t, "Divya")),
    "pocket": ("Pocket TTS Hindi (new)", "CC BY 4.0", "pocket", pocket),
}


def make(group):
    LAB.mkdir(parents=True, exist_ok=True)
    for key, (label, lic, grp, fn) in VOICES.items():
        if grp != group:
            continue
        d = LAB / key
        d.mkdir(exist_ok=True)
        meta = {"key": key, "voice": label, "licence": lic}
        try:
            t0 = time.time()
            fn("नमस्ते।")                                # load the model first, so speed counts speaking only
            meta["load_seconds"] = round(time.time() - t0, 1)
            gen = 0.0
            for i, line in enumerate(LINES):
                t0 = time.time()
                audio, sr = fn(line)
                gen += time.time() - t0
                sf.write(d / f"line-{i}.wav", resample(audio, sr), SR)
            meta.update(ok=True, make_seconds=round(gen, 1))
        except Exception as e:  # noqa: BLE001
            msg = f"{type(e).__name__}: {str(e)[:400]}"
            if re.search(r"gated|401|403|restricted|accept", msg, re.I):
                msg = "needs a Hugging Face sign-in to download (gated model): " + msg
            meta.update(ok=False, error=msg)
            traceback.print_exc()
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(meta, ensure_ascii=False))


# ------------------------------------------------------------------ judging
def card(n, wav_path, out_path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x0f172a:s=720x1280:r=25",
                    "-i", str(wav_path), "-vf",
                    f"drawtext=fontfile={FONT}:text='Voice {n}':fontcolor=white:fontsize=120:"
                    "x=(w-text_w)/2:y=(h-text_h)/2",
                    "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100",
                    str(out_path)], check=True)


def judge():
    import torch
    from asr_check import transcribe, unclear
    mos = torch.hub.load("tarepan/SpeechMOS:v1.2.0", "utmos22_strong", trust_repo=True)
    results, parts = [], []
    words = sum(len(line.split()) for line in LINES)
    for key in VOICES:
        mf = LAB / key / "meta.json"
        if not mf.exists():
            continue
        row = json.loads(mf.read_text(encoding="utf-8"))
        if not row.get("ok"):
            results.append(row)
            continue
        clips = [sf.read(LAB / key / f"line-{i}.wav", dtype="float32")[0] for i in range(len(LINES))]
        spoken = sum(len(c) for c in clips) / SR
        heard = [transcribe(c, "hinglish") for c in clips]
        miss = [w for line, h in zip(LINES, heard) for w in (unclear(line, h) or [])]
        with torch.inference_mode():
            scores = [float(mos(torch.from_numpy(resample(c, SR, 16000)).unsqueeze(0), 16000)) for c in clips]
        row.update(audio_seconds=round(spoken, 1), speed=round(row["make_seconds"] / spoken, 1),
                   match=round(100 * (1 - len(miss) / words)), unclear=miss, heard=heard,
                   naturalness=round(float(np.mean(scores)), 2), naturalness_lines=[round(s, 2) for s in scores])
        results.append(row)
    # the numbered clip: voices in a fixed order, labels only in the json (so listening is blind)
    n = 0
    gap = np.zeros(int(0.6 * SR), np.float32)
    for row in results:
        if not row.get("ok"):
            continue
        n += 1
        row["n"] = n
        clips = [sf.read(LAB / row["key"] / f"line-{i}.wav", dtype="float32")[0] for i in range(len(LINES))]
        audio = np.concatenate([np.zeros(int(0.8 * SR), np.float32)] + [x for c in clips for x in (c, gap)])
        audio = audio / (np.max(np.abs(audio)) or 1) * 0.9
        wav = OUT / f"voice-lab-{n}.wav"
        sf.write(wav, audio, SR)
        mp4 = OUT / f"voice-lab-{n}.mp4"
        card(n, wav, mp4)
        parts.append(mp4)
    if parts:
        lst = OUT / "voice-lab-list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                        str(OUT / "voice-lab.mp4")], check=True)
    (OUT / "voice-lab.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{'#':>2}  {'voice':<36} {'natural':>7} {'match':>5} {'speed':>7}")
    for r in sorted(results, key=lambda r: -r.get("naturalness", 0)):
        if r.get("ok"):
            print(f"{r['n']:>2}  {r['voice']:<36} {r['naturalness']:>7} {r['match']:>4}% {r['speed']:>6}x  "
                  f"unclear={r['unclear']}")
        else:
            print(f"--  {r['voice']:<36} FAILED: {r['error'][:200]}")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "make":
        make(sys.argv[2])
    elif len(sys.argv) >= 2 and sys.argv[1] == "judge":
        judge()
    else:
        sys.exit(__doc__)
