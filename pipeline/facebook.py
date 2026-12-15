"""Post each Reel to the channel's Facebook Page too (Meta's Facebook Reels Publishing API).

Secret: FB_PAGE_TOKEN, a never-expiring system-user token from the business portfolio with
pages_show_list, pages_read_engagement and pages_manage_posts on the Page. Optional config:
"facebook": {"enabled": true, "page_name": "..."} (or "page_id").
Facebook posting never blocks Instagram: any error is logged and the Instagram post stands.
"""
import os
import time
from pathlib import Path

import requests

VER = os.environ.get("FB_API_VERSION", "v25.0")
GRAPH = "https://graph.facebook.com"


class FBError(RuntimeError):
    pass


def _check(r):
    if r.status_code >= 400:
        raise FBError(f"{r.request.method} {r.url.split('?')[0]} -> {r.status_code}: {r.text[:500]}")
    return r.json()


def page_access(token, cfg):
    """Find the Page and its own access token."""
    want_id = str(cfg.get("page_id") or "").strip()
    want_name = (cfg.get("page_name") or "").strip().lower()
    pages = _check(requests.get(f"{GRAPH}/{VER}/me/accounts", timeout=60,
                                params={"fields": "id,name,access_token", "access_token": token})).get("data", [])
    for p in pages:
        if (want_id and p["id"] == want_id) or (want_name and p["name"].lower() == want_name):
            return p
    if len(pages) == 1 and not (want_id or want_name):
        return pages[0]
    if pages and not want_id and not want_name:
        return pages[0]
    raise FBError(f"Page not reachable with FB_PAGE_TOKEN (found: {[p['name'] for p in pages]})")


def publish_reel(page, video_path, description, log=print):
    pid, ptok = page["id"], page["access_token"]
    s = _check(requests.post(f"{GRAPH}/{VER}/{pid}/video_reels", timeout=60,
                             data={"upload_phase": "start", "access_token": ptok}))
    vid = s["video_id"]
    url = s.get("upload_url") or f"https://rupload.facebook.com/video-upload/{VER}/{vid}"
    size = Path(video_path).stat().st_size
    log(f"facebook: uploading {size / 1e6:.1f} MB as video {vid}")
    with open(video_path, "rb") as fh:
        _check(requests.post(url, data=fh, timeout=600, headers={
            "Authorization": f"OAuth {ptok}", "offset": "0", "file_size": str(size)}))
    _check(requests.post(f"{GRAPH}/{VER}/{pid}/video_reels", timeout=60, data={
        "upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
        "description": description, "access_token": ptok}))
    for _ in range(40):  # up to ~10 minutes
        st = _check(requests.get(f"{GRAPH}/{VER}/{vid}", timeout=60,
                                 params={"fields": "status,permalink_url", "access_token": ptok}))
        status = st.get("status", {})
        if status.get("video_status") == "error" or (status.get("processing_phase") or {}).get("status") == "error":
            raise FBError(f"facebook processing failed: {status}")
        if (status.get("publishing_phase") or {}).get("status") == "complete" or status.get("video_status") == "ready":
            link = st.get("permalink_url") or ""
            if link.startswith("/"):
                link = "https://www.facebook.com" + link
            return {"video_id": vid, "permalink": link}
        time.sleep(15)
    return {"video_id": vid, "permalink": "", "note": "still processing"}


def maybe_publish(cfg, video_path, caption, log=print):
    fb_cfg = cfg.get("facebook") or {}
    token = os.environ.get("FB_PAGE_TOKEN", "").strip()
    if not fb_cfg.get("enabled") or not token:
        return None
    try:
        page = page_access(token, fb_cfg)
        res = publish_reel(page, video_path, caption, log)
        log(f"facebook: posted {res.get('permalink') or res['video_id']}")
        return res
    except Exception as e:  # noqa: BLE001
        log(f"facebook: not posted ({str(e)[:300]})")
        return {"error": str(e)[:300]}
