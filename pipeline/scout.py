#!/usr/bin/env python3
"""Scout Agent: every day, lists new and trending free tools that could make the reels better.

GitHub (new repos for video generation, image-to-video, Hindi/Indian TTS, upscaling) and Hugging Face
(trending models by task), with their licence, so the weekly upgrade only considers tools that allow
commercial use. Writes stats/scout.json. Reads only public listings; changes nothing in the pipeline."""
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "stats" / "scout.json"
OK_LICENCES = {"apache-2.0", "mit", "bsd-3-clause", "bsd-2-clause", "openrail", "openrail++", "creativeml-openrail-m",
               "cc-by-4.0", "cc0-1.0", "mpl-2.0", "unlicense", "other"}   # "other": read before use
GH_QUERIES = ["text-to-video", "image-to-video", "video generation model", "video diffusion", "hindi tts",
              "indian languages text to speech", "expressive tts", "video upscaling", "frame interpolation",
              "comfyui video workflow", "3d diorama", "music generation"]
HF_TASKS = ["image-to-video", "text-to-video", "text-to-image", "text-to-speech", "text-to-audio"]


def get(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "insta-auto-videos-scout", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def github(since):
    h = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        h["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    seen, out = set(), []
    for q in GH_QUERIES:
        query = f'{q} created:>{since} stars:>50'
        url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
            {"q": query, "sort": "stars", "order": "desc", "per_page": 8})
        try:
            items = get(url, h).get("items", [])
        except Exception as e:  # noqa: BLE001
            print(f"github '{q}': {e}")
            continue
        for it in items:
            if it["full_name"] in seen:
                continue
            seen.add(it["full_name"])
            lic = ((it.get("license") or {}).get("spdx_id") or "none").lower()
            out.append({"repo": it["full_name"], "url": it["html_url"], "stars": it["stargazers_count"],
                        "created": it["created_at"][:10], "license": lic, "query": q,
                        "about": (it.get("description") or "")[:200], "commercial_ok": lic in OK_LICENCES})
    return sorted(out, key=lambda x: -x["stars"])[:40]


def huggingface():
    out = []
    for task in HF_TASKS:
        url = "https://huggingface.co/api/models?" + urllib.parse.urlencode(
            {"pipeline_tag": task, "sort": "trendingScore", "limit": 12})
        try:
            items = get(url)
        except Exception as e:  # noqa: BLE001
            print(f"huggingface '{task}': {e}")
            continue
        for it in items:
            tags = it.get("tags") or []
            lic = next((t.split(":", 1)[1] for t in tags if t.startswith("license:")), "unknown").lower()
            out.append({"model": it["id"], "url": f"https://huggingface.co/{it['id']}", "task": task,
                        "likes": it.get("likes", 0), "downloads": it.get("downloads", 0),
                        "created": (it.get("createdAt") or "")[:10], "license": lic,
                        "commercial_ok": lic in OK_LICENCES})
    return out


def main():
    now = datetime.now(timezone.utc)
    since = (now - timedelta(days=45)).strftime("%Y-%m-%d")
    old = {}
    try:
        old = json.loads(OUT.read_text())
    except (OSError, ValueError):
        pass
    known = {x.get("repo") or x.get("model") for x in old.get("github", []) + old.get("huggingface", [])}
    gh, hf = github(since), huggingface()
    for x in gh + hf:
        x["new"] = (x.get("repo") or x.get("model")) not in known
    data = {"updated_at": now.isoformat(), "note": "Candidates only. The weekly upgrade tests one before adopting it; "
            "licences marked 'other' or 'unknown' must be read first.", "github": gh, "huggingface": hf}
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    fresh = [x for x in gh + hf if x["new"] and x["commercial_ok"]]
    print(f"scout: {len(gh)} GitHub repos, {len(hf)} Hugging Face models, {len(fresh)} new with a usable licence")
    for x in fresh[:15]:
        print(" -", x.get("repo") or x.get("model"), x.get("stars", x.get("likes")), x["license"], x.get("task", x.get("query")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
