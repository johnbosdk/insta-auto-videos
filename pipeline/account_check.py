#!/usr/bin/env python3
"""Account health check: profile, how each reel is published, what viewers do after watching
(follows, profile visits), and who is being reached. Prints only; changes nothing."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import instagram as ig  # noqa: E402

tok = ig.refresh_token()["token"]
acct = ig.account(tok)
iid = acct["ig_id"]


def g(path, **p):
    try:
        return ig.get(path, tok, **p)
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:300]}


def show(title, x):
    print(f"== {title}: {json.dumps(x, ensure_ascii=False)[:3000]}", flush=True)


for f in ("username", "name", "biography", "website", "profile_picture_url", "followers_count", "follows_count",
          "media_count", "account_type"):
    r = g(iid, fields=f)
    show(f"profile {f}", r.get(f, r.get("error", "(empty)")) if f != "profile_picture_url" else
         ("set" if r.get(f) else r.get("error", "NOT SET")))

media = g(f"{iid}/media", fields="id,caption,media_product_type,media_type,permalink,timestamp,like_count,"
                                 "comments_count,is_shared_to_feed", limit=20)
show("media list error", media.get("error")) if "error" in media else None
for m in media.get("data", []):
    row = {k: m.get(k) for k in ("timestamp", "media_product_type", "is_shared_to_feed", "like_count", "comments_count")}
    row["caption_start"] = (m.get("caption") or "")[:60]
    row["caption_len"] = len(m.get("caption") or "")
    for metric in ("reach", "views", "follows", "profile_visits", "profile_activity", "shares", "saved",
                   "ig_reels_avg_watch_time", "reels_skip_rate", "crossposted_views", "facebook_views"):
        r = g(f"{m['id']}/insights", metric=metric)
        if "error" in r:
            row[metric] = "n/a"
        else:
            d = (r.get("data") or [{}])[0]
            v = (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value"))
            row[metric] = v
    show(m.get("permalink", m["id"]), row)

now = int(time.time())
for metric in ("reach", "profile_views", "accounts_engaged", "follows_and_unfollows", "profile_links_taps", "views"):
    r = g(f"{iid}/insights", metric=metric, period="day", metric_type="total_value", since=now - 6 * 86400, until=now)
    show(f"account 6 days {metric}", r.get("data", r.get("error")))
for metric in ("reached_audience_demographics", "engaged_audience_demographics", "follower_demographics"):
    for bd in ("country", "age", "city"):
        r = g(f"{iid}/insights", metric=metric, period="lifetime", timeframe="this_week", breakdown=bd,
              metric_type="total_value")
        show(f"{metric} by {bd}", r.get("data", r.get("error")))
