"""Pronunciation lab: say one word several ways with the real voice, then check each version.

For every case: Whisper transcript, a phoneme recogniser's IPA (what sounds were actually made), and a
numbered clip (out/pron-lab-choices.mp4) so a person can pick the right one by ear.
Run on GitHub with the workflow input pron_lab.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import tts  # noqa: E402
from asr_check import transcribe, load_model  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
SR = 24000
_ph = None


def phonemes(audio):
    """IPA of what was said (wav2vec2 xlsr-53 espeak phoneme model, Apache-2.0)."""
    global _ph
    try:
        import torch
        from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
        if _ph is None:
            name = "facebook/wav2vec2-xlsr-53-espeak-cv-ft"
            _ph = (Wav2Vec2Processor.from_pretrained(name), Wav2Vec2ForCTC.from_pretrained(name).eval())
        proc, model = _ph
        n = int(len(audio) * 16000 / SR)
        a16 = np.interp(np.linspace(0, len(audio) - 1, n), np.arange(len(audio)), audio).astype(np.float32)
        with torch.no_grad():
            logits = model(proc(a16, sampling_rate=16000, return_tensors="pt").input_values).logits
        return proc.batch_decode(torch.argmax(logits, dim=-1))[0]
    except Exception as e:  # noqa: BLE001
        return f"(phonemes unavailable: {e})"


def synth(client, ssml, voice, engine, code):
    r = client.synthesize_speech(Text=ssml, TextType="ssml", VoiceId=voice, Engine=engine, LanguageCode=code,
                                 OutputFormat="mp3", SampleRate=str(SR))
    mp3 = r["AudioStream"].read()
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", str(SR), "pipe:1"],
                         input=mp3, capture_output=True, check=True).stdout
    return np.frombuffer(pcm, dtype=np.float32).copy()


def ass_time(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def main():
    OUT.mkdir(exist_ok=True)
    import boto3
    import soundfile as sf
    client = boto3.client("polly", region_name=os.environ.get("AWS_REGION", "us-east-1"))
    lab = json.loads((ROOT / "assets" / "pron_lab.json").read_text(encoding="utf-8"))
    voice, engine, code = tts.voice_config()["polly"][lab.get("lang", "hinglish")]
    load_model()
    lines, track, events, t = ["# Pronunciation lab", ""], [], [], 0.0
    gap = np.zeros(int(0.35 * SR), np.float32)
    for n, c in enumerate(lab["cases"], 1):
        body = lab["carrier"].replace("{w}", c["w"])
        try:
            audio = synth(client, f"<speak>{body}</speak>", voice, engine, code)
            num = synth(client, f"<speak>नंबर {n}</speak>", voice, engine, code)
        except Exception as e:  # noqa: BLE001
            lines += [f"## {n}. {c['label']}", f"- ERROR (voice refused it): {str(e)[:200]}", ""]
            print(lines[-2], flush=True)
            continue
        heard = transcribe(audio, "hi")
        ipa = phonemes(audio)
        lines += [f"## {n}. {c['label']}", f"- given: {re.sub(r'<[^>]+>', '', body)}",
                  f"- heard: {heard}", f"- sounds (IPA): {ipa}", ""]
        print("\n".join(lines[-5:]), flush=True)
        seg = np.concatenate([num, gap, audio, gap, gap])
        events.append((t, t + len(seg) / SR, n, c["label"]))
        track.append(seg)
        t += len(seg) / SR
    (OUT / "pron-lab.md").write_text("\n".join(lines), encoding="utf-8")
    if not track:
        return
    sf.write(OUT / "pron-lab.wav", np.concatenate(track), SR)
    font = ROOT / "assets" / "fonts"
    ass = ["[Script Info]", "PlayResX: 1080", "PlayResY: 1920", "", "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BorderStyle, Outline, Alignment, MarginV",
           "Style: Num,Poppins,420,&H0000D7FF,&H00000000,1,0,5,0",
           "Style: Lab,Noto Sans Devanagari,70,&H00FFFFFF,&H00000000,1,0,2,520", "", "[Events]",
           "Format: Layer, Start, End, Style, Text"]
    for a, b, n, label in events:
        ass.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Num,{n}")
        ass.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Lab,{label}")
    (OUT / "pron-lab.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x101826:s=1080x1920:r=30:d={t:.2f}",
                    "-i", str(OUT / "pron-lab.wav"), "-vf", f"ass={OUT / 'pron-lab.ass'}:fontsdir={font}:shaping=complex",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    str(OUT / "pron-lab-choices.mp4")], check=True)
    print(f"clip: {t:.1f} s, {len(events)} versions", flush=True)


if __name__ == "__main__":
    main()
