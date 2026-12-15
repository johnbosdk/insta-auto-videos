"""Prove that posting would work, without posting anything.

Instagram: creates an empty Reel container with the AI label (no video uploaded, never published;
Meta discards it after 24 hours). Facebook: opens a Reel upload session on the Page and deletes it.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import requests  # noqa: E402

import instagram as ig  # noqa: E402
import facebook as fb  # noqa: E402
from common import load_config  # noqa: E402


def main():
    cfg = load_config()
    tok = ig.refresh_token()["token"]
    acct = ig.account(tok)
    try:
        c = ig.post(f"{acct['ig_id']}/media", tok, media_type="REELS", upload_type="resumable",
                    caption="publish check (never published)", is_ai_generated="true")
        print(f"instagram: OK, can create Reels with the AI label (container {c.get('id')}, not published)")
    except ig.IGError as e:
        print(f"instagram: PROBLEM {str(e)[:400]}")
    ftok = os.environ.get("FB_PAGE_TOKEN", "")
    if ftok:
        try:
            page = fb.page_access(ftok, cfg.get("facebook") or {})
            s = fb._check(requests.post(f"{fb.GRAPH}/{fb.VER}/{page['id']}/video_reels", timeout=60,
                                        data={"upload_phase": "start", "access_token": page["access_token"]}))
            vid = s.get("video_id")
            d = requests.delete(f"{fb.GRAPH}/{fb.VER}/{vid}", timeout=60,
                                params={"access_token": page["access_token"]})
            print(f"facebook: OK, can start Reel uploads on '{page['name']}' (test session {vid} "
                  f"{'deleted' if d.status_code < 400 else 'left unfinished: ' + d.text[:120]})")
        except Exception as e:  # noqa: BLE001
            print(f"facebook: PROBLEM {str(e)[:400]}")


if __name__ == "__main__":
    main()
