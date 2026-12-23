"""After posting: also put the 12:30 and 20:30 reels on YouTube as public Shorts (user's yes, 23 Dec 2026).
Only reels posted in this run have their video in out/, so older reels are never touched."""
from common import POSTED, ROOT, read_json, write_json
import yt_post

slots = read_json(ROOT / "config.json").get("youtube_slots") or []
for f in sorted(POSTED.glob("*.json")):
    rec = read_json(f)
    video = ROOT / "out" / f"{rec.get('id')}.mp4"
    if rec.get("youtube") or str(rec.get("post_at", ""))[11:16] not in slots or not video.exists():
        continue
    rec["youtube"] = yt_post.upload(video, rec)
    write_json(f, rec)
    print("youtube:", rec["youtube"])
