#!/usr/bin/env python3
"""Hashtag Scout: the top public reels for chosen hashtags, through Instagram's official hashtag search
(no scraping). Saves likes, comments, captions and links to stats/hashtags.json as inspiration for the
weekly upgrade and the script writers. Never copy: ideas and styles only. Instagram allows 30 different
hashtags per 7 days, so the list stays short."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import instagram as ig  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TAGS = ["3danimation", "aianimation", "aivideo", "sciencefacts", "engineering", "factsinhindi"]

tok = ig.refresh_token()["token"]
iid = ig.account(tok)["ig_id"]
out, errors = {}, {}
for tag in TAGS:
    try:
        hid = ig.get("ig_hashtag_search", tok, user_id=iid, q=tag)["data"][0]["id"]
        media = ig.get(f"{hid}/top_media", tok, user_id=iid, limit=50,
                       fields="id,caption,media_type,media_product_type,like_count,comments_count,permalink,timestamp")
        reels = [m for m in media.get("data", []) if m.get("media_type") == "VIDEO"]
        reels.sort(key=lambda m: -((m.get("like_count") or 0) + 5 * (m.get("comments_count") or 0)))
        out[tag] = [{"likes": m.get("like_count"), "comments": m.get("comments_count"), "link": m.get("permalink"),
                     "posted": (m.get("timestamp") or "")[:10], "caption": (m.get("caption") or "")[:220]}
                    for m in reels[:12]]
        print(f"#{tag}: {len(reels)} reels; best:")
        for r in out[tag][:5]:
            print(f"   {r['likes']} likes, {r['comments']} comments: {r['caption'][:90]!r} {r['link']}")
    except Exception as e:  # noqa: BLE001
        errors[tag] = str(e)[:300]
        print(f"#{tag}: {errors[tag]}")
(ROOT / "stats" / "hashtags.json").write_text(json.dumps(
    {"updated_at": datetime.now(timezone.utc).isoformat(), "note": "Inspiration only: never copy.",
     "tags": out, "errors": errors}, indent=1, ensure_ascii=False))
sys.exit(0 if out else 1)
