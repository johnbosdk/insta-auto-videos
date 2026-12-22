#!/usr/bin/env python3
"""Ask a free Gemini model to LISTEN to a finished reel and judge its audio.  python pipeline/judge_audio.py reel.mp4"""
import base64, json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from auto_writer import GEMINI, Gemini  # noqa: E402

PROMPT = """You are a strict audio director for Hindi/Hinglish Instagram Reels. Listen to the whole clip.
Compare it with what top Indian explainer creators sound like. Do not flatter. Report in simple English:
1. Voice naturalness out of 10 (robotic or human?), with timestamps of the worst moments.
2. Pace and energy out of 10; does the first 3 seconds grab attention?
3. Pronunciation mistakes: timestamp, the word, how it sounded.
4. Music and sound effects: audible? helpful? missing where?
5. The 3 changes that would improve it most.
Under 250 words."""


def main(video):
    mp3 = Path(tempfile.mkdtemp()) / "a.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-b:a", "128k", str(mp3)], check=True)
    body = json.dumps({"contents": [{"role": "user", "parts": [
        {"inlineData": {"mimeType": "audio/mpeg", "data": base64.b64encode(mp3.read_bytes()).decode()}},
        {"text": PROMPT}]}]}).encode()
    gem = Gemini(os.environ["GEMINI_WRITER_KEY"])
    for attempt in range(3):
        for model in gem.models:
            req = urllib.request.Request(f"{GEMINI}/models/{model}:generateContent", data=body, method="POST",
                                         headers={"Content-Type": "application/json", "x-goog-api-key": gem.key})
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    parts = json.load(r)["candidates"][0]["content"]["parts"]
                print(f"=== VERDICT ({model}) ===\n" + "".join(p.get("text", "") for p in parts) + "\n=== END ===")
                return
            except Exception as e:  # noqa: BLE001
                print(f"{model}: {e}")
        time.sleep(30)
    sys.exit("all free models failed")


if __name__ == "__main__":
    main(sys.argv[1])
