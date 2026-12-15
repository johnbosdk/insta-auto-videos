"""Pronunciation lab: say each test line several ways with the real voice and transcribe it back.

Run on GitHub (workflow input pron_lab). Writes out/pron-lab.md and out/pron-lab-<n>.mp3.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import tts  # noqa: E402
from asr_check import transcribe, unclear, load_model  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"


def main():
    OUT.mkdir(exist_ok=True)
    import boto3
    client = boto3.client("polly", region_name=os.environ.get("AWS_REGION", "us-east-1"))
    lines = ["# Pronunciation lab", ""]
    for v in client.describe_voices(IncludeAdditionalLanguageCodes=True)["Voices"]:
        if v["Id"] in ("Arjun", "Kajal", "Aditi", "Matthew"):
            lines.append(f"- voice {v['Id']}: {v['LanguageCode']} + {v.get('AdditionalLanguageCodes', [])}, "
                         f"engines {v.get('SupportedEngines')}")
    lines.append("")
    vc = tts.voice_config()
    load_model()
    cases = json.loads((ROOT / "assets" / "pron_lab.json").read_text(encoding="utf-8"))["cases"]
    for n, c in enumerate(cases):
        voice, engine, code = vc["polly"][c["lang"]]
        if "ssml" in c:
            req = dict(Text=c["ssml"], TextType="ssml")
            shown = tts.re.sub(r"<[^>]+>", "", c["ssml"])
        else:
            req = dict(Text=tts.to_ssml(c["text"], tts.PACE["normal"]), TextType="ssml")
            shown = c["text"]
        try:
            r = client.synthesize_speech(**req, VoiceId=voice, Engine=engine, LanguageCode=code,
                                         OutputFormat="mp3", SampleRate="24000")
        except Exception as e:  # noqa: BLE001
            lines.append(f"## {c['group']} — {c['label']}\nERROR {e}\n")
            continue
        mp3 = r["AudioStream"].read()
        (OUT / f"pron-lab-{n:02d}.mp3").write_bytes(mp3)
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", "24000",
                              "pipe:1"], input=mp3, capture_output=True, check=True).stdout
        audio = np.frombuffer(pcm, dtype=np.float32)
        heard = transcribe(audio, c["lang"])
        heard_auto = transcribe(audio, "en") if c["lang"] != "en" else ""
        flagged = unclear(shown, heard)
        lines += [f"## {c['group']} — {c['label']}  (pron-lab-{n:02d}.mp3, {voice} {engine})",
                  f"- given:  {shown}", f"- heard:  {heard}"]
        if heard_auto:
            lines.append(f"- heard as English: {heard_auto}")
        lines += [f"- unclear: {' '.join(flagged) or '—'}", ""]
        print("\n".join(lines[-6:]), flush=True)
    (OUT / "pron-lab.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
