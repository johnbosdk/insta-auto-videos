#!/usr/bin/env python3
"""Check scripts before they are queued or rendered.

Usage: python pipeline/validate.py [files...]   (default: every queue/*.json)
Exit code 1 if any script has problems.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import POSTED, QUEUE, parse_time, read_json  # noqa: E402

LANGS = {"en", "hi"}


def problems(script, path=None):
    p = []
    sid = script.get("id", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{3,80}", sid):
        p.append("id must be lowercase letters, digits and dashes")
    if path and Path(path).stem != sid:
        p.append(f"file name must be {sid}.json")
    if (POSTED / f"{sid}.json").exists():
        p.append("this id was already posted")
    if script.get("lang") not in LANGS:
        p.append(f"lang must be one of {sorted(LANGS)}")
    try:
        parse_time(script.get("post_at", ""))
    except Exception as e:  # noqa: BLE001
        p.append(f"post_at: {e}")
    scenes = script.get("scenes") or []
    if not 5 <= len(scenes) <= 9:
        p.append("needs 5-9 scenes")
    total = 0
    for i, sc in enumerate(scenes, 1):
        say, show = sc.get("say", ""), sc.get("show", "")
        n = len(say.split())
        total += n
        if not 3 <= n <= 45:
            p.append(f"scene {i}: 'say' should be 3-45 words (has {n})")
        if not show or len(show.replace("*", "")) > 60:
            p.append(f"scene {i}: 'show' must be 1-60 characters")
        if re.search(r"[{}\\]", say + show):
            p.append(f"scene {i}: no braces or backslashes")
        if i == 1 and n > 16:
            p.append("scene 1 (the hook) must be 16 words or fewer")
        for k in ("image", "image_query", "badge", "emoji"):
            if k in sc and not isinstance(sc[k], str):
                p.append(f"scene {i}: {k} must be text")
    if scenes and not 60 <= total <= 125:
        p.append(f"narration should total 60-125 words (has {total}); shorter videos get watched to the end")
    if scenes and sum(1 for sc in scenes if sc.get("image") or sc.get("image_query")) < len(scenes) / 2:
        p.append("give at least half the scenes an image or image_query")
    sp = script.get("send_prompt", "")
    if sp and len(sp) > 70:
        p.append("send_prompt must be 70 characters or fewer")
    cap = script.get("caption", "")
    if not cap or len(cap) > 1900:
        p.append("caption must be 1-1900 characters")
    tags = script.get("hashtags", [])
    if not 1 <= len(tags) <= 5 or not all(re.fullmatch(r"#\w+", t) for t in tags):
        p.append("1-5 hashtags, each like #word")
    src = script.get("sources", [])
    if not src or not all(str(s).startswith("http") for s in src):
        p.append("at least one source URL is required")
    return p


def main(files):
    files = files or sorted(str(f) for f in QUEUE.glob("*.json"))
    bad = 0
    for f in files:
        try:
            issues = problems(read_json(f), f)
        except Exception as e:  # noqa: BLE001
            issues = [f"not valid JSON: {e}"]
        if issues:
            bad += 1
            print(f"FAIL {f}")
            for i in issues:
                print(f"  - {i}")
        else:
            print(f"ok   {f}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
