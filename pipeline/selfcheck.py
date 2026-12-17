#!/usr/bin/env python3
"""Self-check of posted reels: download each one from Instagram, listen to its whole voice track and report
babble (sounds that aren't words, extra or repeated words), numbers said in English, and unclear words.
Changes nothing: it only writes a report.

    python3 pipeline/selfcheck.py [record-id ...]      # default: every posted Hindi/Hinglish reel
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import requests
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asr_check  # noqa: E402
import instagram as ig  # noqa: E402
from common import posted_records  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "out" / "selfcheck"


def check_one(rec, token):
    OUT.mkdir(parents=True, exist_ok=True)
    url = ig.get(rec["media_id"], token, fields="media_url")["media_url"]
    mp4 = OUT / f"{rec['id']}.mp4"
    mp4.write_bytes(requests.get(url, timeout=120).content)
    wav = OUT / f"{rec['id']}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-ac", "1", "-ar", "16000", str(wav)], check=True)
    audio, sr = sf.read(wav, dtype="float32")
    lang = rec.get("lang", "hi")
    heard, timings = [], []
    step, win = 19.0, 20.0                    # 20 s pieces: long audio makes the recogniser skip parts
    t = 0.0
    while t < len(audio) / sr:
        part = audio[int(t * sr):int((t + win) * sr)]
        h, tm = asr_check.transcribe(part, lang, sr, words=True)
        tm = [(a + t, b + t, w) for a, b, w in tm if t == 0 or a >= 1.0]   # drop the 1 s overlap
        heard.append(" ".join(w.strip() for _, _, w in tm) if t else h)
        timings += tm
        t += step
    heard = " ".join(heard)
    expected = " ".join(sc["say"] for sc in rec["scenes"])
    try:                                      # the spoken follow line is added to the last scene at render time
        from render import FOLLOW_LINE
        cands = [expected] + [expected + " " + say for _, say in FOLLOW_LINE.get(lang, [])]
    except Exception:  # noqa: BLE001
        cands = [expected]
    flagged = min((asr_check.unclear(c, heard, None, lang) for c in cands), key=len)
    flagged += [f"{w} (English number)" for w in asr_check.english_numbers(heard)]
    middle, tail = asr_check.wordless_sound(audio, timings, sr, min_len=0.6)
    near = []
    for a, b in middle:                     # what the recogniser wrote just around each wordless stretch
        ws = [w for s, e, w in timings if e >= a - 1.0 and s <= b + 1.0]
        near.append({"at": f"{a:.1f}-{b:.1f}s", "around": "".join(ws).strip()})
    return {"id": rec["id"], "lang": lang, "permalink": rec.get("permalink"), "flags": flagged,
            "wordless": near, "after_last_word": tail, "heard": heard}


def main():
    want = set(sys.argv[1:])
    recs = [r for r in posted_records() if r.get("lang") in ("hi", "hinglish") and r.get("media_id")
            and (not want or r["id"] in want)]
    token = ig.load_token()["token"]
    report = []
    for r in recs:
        try:
            rep = check_one(r, token)
        except Exception as e:  # noqa: BLE001
            rep = {"id": r["id"], "error": str(e)[:200]}
        report.append(rep)
        bad = rep.get("flags") or rep.get("wordless") or rep.get("error")
        print(f"{'PROBLEM' if bad else 'ok':8s} {r['id']}")
        for k in ("error", "flags", "wordless", "after_last_word"):
            if rep.get(k):
                print(f"         {k}: {rep[k]}")
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
