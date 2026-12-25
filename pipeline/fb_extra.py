#!/usr/bin/env python3
"""Facebook Page stories and photo posts for the weekly Creator Dashboard goals (user, 25 Dec 2026).
Posts only what the plan file lists, each item once (state/fb_extra_done.json). Never deletes or edits anything.

  python pipeline/fb_extra.py fb_extra/<plan>.json test   # first story only
  python pipeline/fb_extra.py fb_extra/<plan>.json all
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import facebook as fb  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DONE = ROOT / "state" / "fb_extra_done.json"


def clean(e):
    return re.sub(r"access_token=[^&\s'\"]+", "access_token=***", str(e))[:500]


def post(page, path, data=None, **kw):
    data = {**(data or {}), "access_token": page["access_token"]}
    return fb._check(requests.post(f"{fb.GRAPH}/{fb.VER}/{page['id']}/{path}", data=data, timeout=180, **kw))


def get(page, path, **params):
    return fb._check(requests.get(f"{fb.GRAPH}/{fb.VER}/{page['id']}/{path}", timeout=60,
                                  params={**params, "access_token": page["access_token"]}))


def photo(page, image, data):
    with open(ROOT / image, "rb") as fh:
        return post(page, "photos", data, files={"source": fh})


def photo_story(page, item):
    pid = photo(page, item["image"], {"published": "false"})["id"]
    return post(page, "photo_stories", {"photo_id": pid})


def video_story(page, item):
    """item["video"] is a file name on the approved branch: a reel already posted on the Page."""
    with tempfile.NamedTemporaryFile(suffix=".mp4") as tmp:
        subprocess.run(["git", "show", f"origin/approved:{item['video']}"], cwd=ROOT, stdout=tmp, check=True)
        tmp.flush()
        s = post(page, "video_stories", {"upload_phase": "start"})
        size = os.path.getsize(tmp.name)
        with open(tmp.name, "rb") as fh:
            fb._check(requests.post(s["upload_url"], data=fh, timeout=600, headers={
                "Authorization": f"OAuth {page['access_token']}", "offset": "0", "file_size": str(size)}))
    for n in range(10):
        try:
            return post(page, "video_stories", {"upload_phase": "finish", "video_id": s["video_id"]})
        except fb.FBError:
            if n == 9:
                raise
            time.sleep(20)      # still processing


def photo_post(page, item):
    data = {"caption": item["caption"]}
    when = item.get("at")
    if when and datetime.fromisoformat(when).timestamp() > time.time() + 15 * 60:
        data.update(published="false", unpublished_content_type="SCHEDULED",
                    scheduled_publish_time=str(int(datetime.fromisoformat(when).timestamp())))
    r = photo(page, item["image"], data)
    return {**r, "scheduled": "scheduled_publish_time" in data}


def report(page):
    """Read-only: what the Page shows now."""
    for label, fn in (
        ("stories", lambda: [(x.get("media_type"), x.get("status")) for x in get(page, "stories", limit=30)["data"]]),
        ("scheduled posts", lambda: [x.get("scheduled_publish_time") for x in
                                     get(page, "scheduled_posts", fields="id,scheduled_publish_time")["data"]]),
        ("posts with comments", lambda: [(x["comments"]["summary"].get("total_count"), x.get("permalink_url")) for x in
                                         get(page, "posts", limit=60,
                                             fields="permalink_url,comments.summary(true).limit(0)")["data"]
                                         if x.get("comments", {}).get("summary", {}).get("total_count")]),
    ):
        try:
            rows = fn()
            print(f"{label}: {len(rows)} {rows}")
        except Exception as e:  # noqa: BLE001
            print(f"{label}: could not read ({clean(e)})")


def main():
    plan = json.loads((ROOT / sys.argv[1]).read_text())
    only = sys.argv[2] if len(sys.argv) > 2 else "test"
    cfg = json.loads((ROOT / "config.json").read_text()).get("facebook") or {}
    try:
        page = fb.page_access(os.environ["FB_PAGE_TOKEN"].strip(), cfg)
    except Exception as e:  # noqa: BLE001
        sys.exit(f"cannot reach the Page: {clean(e)}")
    done = json.loads(DONE.read_text()) if DONE.exists() else {}
    items = plan["stories"][:1] if only == "test" else plan["stories"] + plan["posts"]
    failed = 0
    for it in items:
        if it["id"] in done:
            print(f"{it['id']}: already done")
            continue
        try:
            fn = photo_post if "caption" in it else video_story if "video" in it else photo_story
            res = fn(page, it)
            done[it["id"]] = res
            DONE.write_text(json.dumps(done, indent=1))
            print(f"{it['id']}: OK {res}")
            time.sleep(20)
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"{it['id']}: FAILED {clean(e)}")
    report(page)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
