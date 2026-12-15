"""Instagram's official API (Instagram API with Instagram Login).

Secrets: IG_ACCESS_TOKEN is the token you pasted into GitHub once. It never
changes there. Refreshed tokens are kept in state/ig_token.enc, encrypted
with a key derived from that secret, so the public repo never shows a usable
token and you never have to paste a new one.
"""
import base64
import hashlib
import json
import os
import time
from pathlib import Path

import requests
from cryptography.fernet import Fernet, InvalidToken

from common import STATE

GRAPH = os.environ.get("IG_GRAPH", "https://graph.instagram.com")
VER = os.environ.get("IG_API_VERSION", "v25.0")
TOKEN_FILE = STATE / "ig_token.enc"


class IGError(RuntimeError):
    pass


# ----------------------------------------------------------------- token

def _fernet():
    seed = os.environ.get("IG_ACCESS_TOKEN", "")
    if not seed:
        raise IGError("IG_ACCESS_TOKEN secret is missing")
    key = hashlib.sha256(("insta-auto-videos/v1:" + seed).encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def load_token():
    if TOKEN_FILE.exists():
        try:
            return json.loads(_fernet().decrypt(TOKEN_FILE.read_bytes()))
        except InvalidToken:
            pass  # secret was replaced with a new token: start from it
    return {"token": os.environ["IG_ACCESS_TOKEN"], "refreshed_at": 0}


def save_token(data):
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_bytes(_fernet().encrypt(json.dumps(data).encode()))


def refresh_token(min_age_days=6):
    data = load_token()
    if time.time() - data.get("refreshed_at", 0) < min_age_days * 86400:
        return data
    r = requests.get(f"{GRAPH}/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": data["token"]}, timeout=30)
    if r.status_code != 200:
        # Instagram refuses to refresh tokens younger than 24 hours; the
        # current token still works, so carry on and try again next run.
        print(f"warning: token refresh skipped: {r.text[:200]}")
        return data
    j = r.json()
    data = {"token": j["access_token"], "refreshed_at": int(time.time()),
            "expires_at": int(time.time()) + int(j.get("expires_in", 0))}
    save_token(data)
    return data


# ----------------------------------------------------------------- API calls

def _check(r):
    if r.status_code >= 400:
        raise IGError(f"{r.request.method} {r.url.split('?')[0]} -> {r.status_code}: {r.text[:500]}")
    return r.json()


def get(path, token, **params):
    params["access_token"] = token
    return _check(requests.get(f"{GRAPH}/{VER}/{path}", params=params, timeout=60))


def post(path, token, **data):
    data["access_token"] = token
    return _check(requests.post(f"{GRAPH}/{VER}/{path}", data=data, timeout=120))


def account(token):
    me = get("me", token, fields="user_id,username,account_type,followers_count,media_count")
    me["ig_id"] = me.get("user_id") or me["id"]
    return me


def publishing_quota(token, ig_id):
    try:
        d = get(f"{ig_id}/content_publishing_limit", token, fields="quota_usage,config")
        return d.get("data", [{}])[0]
    except IGError:
        return {}


def publish_reel(token, ig_id, video_path, caption, thumb_offset_ms=0, trial=False, log=print):
    """Resumable upload straight to Meta, so the video never needs public hosting.

    trial=True posts it as a Trial Reel: shown to non-followers first, and
    Instagram shares it with followers automatically if it performs well.
    """
    size = Path(video_path).stat().st_size
    fields = dict(media_type="REELS", upload_type="resumable", caption=caption,
                  share_to_feed="true", thumb_offset=str(int(thumb_offset_ms)))
    if trial:
        fields["trial_params"] = json.dumps({"graduation_strategy": "SS_PERFORMANCE"})
    try:
        c = post(f"{ig_id}/media", token, **fields)
    except IGError as e:
        if not trial:
            raise
        log(f"trial reel refused, posting normally: {str(e)[:200]}")
        fields.pop("trial_params")
        trial = False
        c = post(f"{ig_id}/media", token, **fields)
    cid, uri = c["id"], c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{VER}/{c['id']}"
    log(f"container {cid}, uploading {size / 1e6:.1f} MB")
    with open(video_path, "rb") as fh:
        r = requests.post(uri, data=fh, timeout=600, headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)})
    _check(r)
    for _ in range(60):  # up to ~15 minutes of processing
        s = get(cid, token, fields="status_code,status")
        code = s.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise IGError(f"processing failed: {s}")
        time.sleep(15)
    else:
        raise IGError("processing timed out")
    m = post(f"{ig_id}/media_publish", token, creation_id=cid)
    media_id = m["id"]
    info = get(media_id, token, fields="permalink,timestamp")
    return {"media_id": media_id, "permalink": info.get("permalink"), "timestamp": info.get("timestamp"),
            "trial": trial}


def media_insights(token, media_id):
    wanted = ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions",
              "ig_reels_avg_watch_time", "ig_reels_video_view_total_time"]
    out = {}
    try:
        d = get(f"{media_id}/insights", token, metric=",".join(wanted))
        rows = d.get("data", [])
    except IGError:
        rows = []
        for m in wanted:  # some metrics are not available for every post
            try:
                rows += get(f"{media_id}/insights", token, metric=m).get("data", [])
            except IGError:
                pass
    for row in rows:
        vals = row.get("values") or [{}]
        out[row["name"]] = vals[0].get("value", row.get("total_value", {}).get("value"))
    return out


def follower_countries(token, ig_id):
    try:
        d = get(f"{ig_id}/insights", token, metric="follower_demographics", period="lifetime",
                metric_type="total_value", breakdown="country")
        res = d["data"][0]["total_value"]["breakdowns"][0]["results"]
        return {r["dimension_values"][0]: r["value"] for r in res}
    except (IGError, KeyError, IndexError):
        return {}  # Instagram only reports this once the account has enough followers
