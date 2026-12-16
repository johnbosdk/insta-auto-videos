#!/usr/bin/env python3
"""Remove one published reel from Instagram and Facebook. Used only when the owner asks; deleting is permanent.

  python pipeline/remove_post.py posted/<file>.json            check only: shows what would be deleted
  python pipeline/remove_post.py posted/<file>.json --confirm  delete it on both, move the record to removed/

Run on GitHub with the "Remove a posted reel" workflow (it has the keys).
"""
import argparse
import json
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import facebook as fb  # noqa: E402
import instagram as ig  # noqa: E402
from common import load_config, now_utc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("record")
    ap.add_argument("--confirm", action="store_true")
    a = ap.parse_args()
    path = (ROOT / a.record).resolve()
    if path.parent != (ROOT / "posted").resolve() or not path.exists():
        sys.exit(f"not a posted record: {a.record}")
    rec = json.loads(path.read_text(encoding="utf-8"))
    cfg = load_config()

    tok = ig.refresh_token()["token"]
    media_id = rec.get("media_id")
    igm = ig.get(media_id, tok, fields="id,permalink,timestamp,like_count,comments_count") if media_id else None
    if igm and igm.get("permalink", "").rstrip("/") != str(rec.get("permalink", "")).rstrip("/"):
        sys.exit(f"Instagram reel {media_id} doesn't match the record ({igm.get('permalink')}); stopping")
    print(f"Instagram: {igm}")

    vid = (rec.get("facebook") or {}).get("video_id")
    page = fb.page_access(os.environ["FB_PAGE_TOKEN"].strip(), cfg.get("facebook") or {}) if vid else None
    fbv = None
    if vid:
        fbv = fb._check(requests.get(f"{fb.GRAPH}/{fb.VER}/{vid}", timeout=60,
                                     params={"fields": "id,permalink_url,created_time", "access_token": page["access_token"]}))
    print(f"Facebook: {fbv}")

    if not a.confirm:
        print("check only: nothing deleted (run with --confirm to delete)")
        return
    done = {}
    if igm:
        r = requests.delete(f"{ig.host(tok)}/{ig.VER}/{media_id}", params={"access_token": tok}, timeout=60)
        print(f"Instagram delete -> {r.status_code}: {r.text[:300]}")
        done["instagram"] = r.status_code < 400
    if fbv:
        r = requests.delete(f"{fb.GRAPH}/{fb.VER}/{vid}", params={"access_token": page["access_token"]}, timeout=60)
        print(f"Facebook delete -> {r.status_code}: {r.text[:300]}")
        done["facebook"] = r.status_code < 400
    rec["removed"] = {"at": now_utc().isoformat(), **done}
    if all(done.values()):
        out = ROOT / "removed" / path.name
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        path.unlink()
        print(f"moved record to removed/{path.name}")
    else:
        path.write_text(json.dumps(rec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        sys.exit("not deleted everywhere; see above")


if __name__ == "__main__":
    main()
