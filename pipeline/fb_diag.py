#!/usr/bin/env python3
"""Read-only check: why might the Facebook Page's reels not be visible to other people?
Prints the Page's state and each posted reel's status, privacy and visibility. Changes nothing."""
import json
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import facebook as fb  # noqa: E402
from common import load_config, posted_records  # noqa: E402


def get(path, tok, fields=None, **kw):
    params = {"access_token": tok, **kw}
    if fields:
        params["fields"] = fields
    r = requests.get(f"{fb.GRAPH}/{fb.VER}/{path}", params=params, timeout=60)
    try:
        return r.json()
    except ValueError:
        return {"error": r.text[:300]}


def show(label, d):
    d = {k: v for k, v in d.items() if k not in ("access_token",)} if isinstance(d, dict) else d
    print(f"{label}: {json.dumps(d, ensure_ascii=False)[:1500]}")


def main():
    cfg = load_config()
    page = fb.page_access(os.environ["FB_PAGE_TOKEN"].strip(), cfg.get("facebook") or {})
    pid, tok = page["id"], page["access_token"]
    for fields in ("name,link,is_published,is_unclaimed,verification_status,category,followers_count,fan_count,"
                   "has_transitioned_to_new_page_experience,is_always_open,can_post",
                   "name,is_published,link,followers_count"):
        d = get(pid, tok, fields)
        if "error" not in d:
            break
    show("page", d)
    show("page restrictions", get(pid, tok, "restrictions"))
    reels = get(f"{pid}/video_reels", tok, "id,created_time,description,permalink_url,status,published,privacy", limit=10)
    show("video_reels", reels)
    ids = [str((r.get("facebook") or {}).get("video_id") or (r.get("facebook") or {}).get("id") or "") for r in posted_records()]
    ids += [x.get("id") for x in reels.get("data", [])]
    for vid in dict.fromkeys(i for i in ids if i):
        show(f"video {vid}", get(vid, tok, "id,published,privacy,status,permalink_url,is_crossposting_eligible,"
                                       "backdated_time,scheduled_publish_time,content_category,length,live_status"))
    show("page posts", get(f"{pid}/posts", tok, "id,created_time,message,is_published,privacy,status_type,permalink_url", limit=10))
    show("page videos", get(f"{pid}/videos", tok, "id,created_time,published,privacy,permalink_url", limit=10))


if __name__ == "__main__":
    main()
