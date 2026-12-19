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


def _page_reel(pid, ptok, vid):
    """The reel with this id from the Page's own reels list, or None."""
    try:
        data = _check(requests.get(f"{GRAPH}/{VER}/{pid}/video_reels", timeout=60, params={
            "fields": "id,status,permalink_url", "limit": 25, "access_token": ptok})).get("data", [])
    except FBError:
        return None
    return next((r for r in data if str(r.get("id")) == str(vid)), None)


def publish_reel(page, video_path, description, log=print):
    return finish_reel(page, upload_reel(page, video_path, log), description, log)


def upload_reel(page, video_path, log=print):
    """Upload the video to the Page (not published yet); returns the video id."""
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
    return vid


def finish_reel(page, vid, description, log=print):
    """Publish an uploaded video as a Page reel and wait for its link."""
    pid, ptok = page["id"], page["access_token"]
    fin = {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
           "description": description, "access_token": ptok, "is_ai_generated": "true"}   # AI info label
    try:
        _check(requests.post(f"{GRAPH}/{VER}/{pid}/video_reels", timeout=60, data=fin))
    except FBError as e:
        if "is_ai_generated" not in str(e) and "(#100)" not in str(e):
            raise
        log(f"facebook: AI label parameter refused, publishing without it: {str(e)[:200]}")
        fin.pop("is_ai_generated")
        _check(requests.post(f"{GRAPH}/{VER}/{pid}/video_reels", timeout=60, data=fin))
    missing = 0
    for _ in range(40):  # up to ~10 minutes
        try:
            st = _check(requests.get(f"{GRAPH}/{VER}/{vid}", timeout=60,
                                     params={"fields": "status,permalink_url", "access_token": ptok}))
        except FBError as e:
            # right after "finish" the video can briefly read as "does not exist": wait, then look it up
            # in the Page's reels list instead
            if "does not exist" not in str(e) and "Unsupported get request" not in str(e):
                raise
            missing += 1
            listed = _page_reel(pid, ptok, vid)
            if listed:
                st = listed
            elif missing >= 8:
                raise
            else:
                log(f"facebook: video {vid} not readable yet, waiting ({missing})")
                time.sleep(15)
                continue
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


def maybe_prepare(cfg, video_path, log=print):
    """Upload to the Facebook Page ahead of the post time; None if Facebook is off or the upload failed."""
    fb_cfg = cfg.get("facebook") or {}
    token = os.environ.get("FB_PAGE_TOKEN", "").strip()
    if not fb_cfg.get("enabled") or not token:
        return None
    try:
        page = page_access(token, fb_cfg)
        return {"page": page, "vid": upload_reel(page, video_path, log), "video": str(video_path)}
    except Exception as e:  # noqa: BLE001
        log(f"facebook: upload failed, will try again at the post time ({str(e)[:200]})")
        return {"error": str(e)[:300], "video": str(video_path)}


def maybe_finish(cfg, prep, caption, log=print):
    if prep is None:
        return None
    if "error" in prep:   # the early upload failed: try the whole thing once more now
        return maybe_publish(cfg, prep["video"], caption, log)
    try:
        res = finish_reel(prep["page"], prep["vid"], caption, log)
        log(f"facebook: posted {res.get('permalink') or res['video_id']}")
        return res
    except Exception as e:  # noqa: BLE001
        log(f"facebook: not posted ({str(e)[:300]})")
        return {"error": str(e)[:300]}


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


def check(cfg, log=print):
    """Connection check for the daily stats job: can the key reach the Page and post there?"""
    token = os.environ.get("FB_PAGE_TOKEN", "").strip()
    if not token:
        log("facebook: not connected (no FB_PAGE_TOKEN)")
        return None
    try:
        page = page_access(token, cfg.get("facebook") or {})
        info = _check(requests.get(f"{GRAPH}/{VER}/{page['id']}", timeout=60, params={
            "fields": "name,followers_count,fan_count", "access_token": page["access_token"]}))
        perms = _check(requests.get(f"{GRAPH}/{VER}/me/permissions", timeout=60,
                                    params={"access_token": token})).get("data", [])
        granted = sorted(p["permission"] for p in perms if p.get("status") == "granted")
        log(f"facebook: connected to Page '{info.get('name')}' ({page['id']}), "
            f"{info.get('followers_count', info.get('fan_count', 0))} followers, permissions: {', '.join(granted)}")
        return info
    except Exception as e:  # noqa: BLE001
        log(f"facebook: check failed ({str(e)[:300]})")
        return None
