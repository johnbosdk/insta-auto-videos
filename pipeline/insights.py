#!/usr/bin/env python3
"""Daily job: refresh the token and collect stats the writer learns from.

Writes stats/summary.json: per-video numbers plus averages by language,
posting hour and topic label, and follower countries once Instagram reports them.
"""
import sys
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import instagram as ig  # noqa: E402
from common import STATS, load_config, local_tz, now_utc, parse_time, posted_records, write_json  # noqa: E402


def main():
    cfg = load_config()
    tz = local_tz(cfg)
    try:
        import facebook
        facebook.check(cfg)
    except Exception as e:  # noqa: BLE001
        print(f"facebook check skipped: {e}")
    tok = ig.refresh_token()["token"]
    acct = ig.account(tok)
    quota = ig.publishing_quota(tok, acct["ig_id"])
    print(f"connected: @{acct.get('username')} ({acct.get('followers_count', 0)} followers, "
          f"{acct.get('media_count', 0)} posts), {'unified' if ig.is_unified(tok) else 'instagram'} login, "
          f"publishing quota used today: {quota.get('quota_usage', '?')}")
    cutoff = now_utc() - timedelta(days=45)
    videos = []
    for r in posted_records():
        t = parse_time(r["posted_at"])
        if t < cutoff or not r.get("media_id"):
            continue
        m = ig.media_insights(tok, r["media_id"])
        videos.append({
            "id": r["id"], "lang": r.get("lang"), "label": r.get("label"), "title": r.get("title"),
            "posted_at_ist": t.astimezone(tz).strftime("%Y-%m-%d %H:%M"),
            "hour_ist": t.astimezone(tz).hour, "duration": r.get("duration"),
            "permalink": r.get("permalink"), **m,
        })

    def avg_by(key):
        g = defaultdict(list)
        for v in videos:
            g[str(v.get(key))].append(v)
        out = {}
        for k, vs in g.items():
            out[k] = {"videos": len(vs)}
            for metric in ("views", "reach", "shares", "saved", "ig_reels_avg_watch_time"):
                nums = [v[metric] for v in vs if isinstance(v.get(metric), (int, float))]
                if nums:
                    out[k][f"avg_{metric}"] = round(sum(nums) / len(nums), 1)
        return out

    summary = {
        "updated_at": now_utc().isoformat(),
        "account": {k: acct.get(k) for k in ("username", "followers_count", "media_count", "account_type")},
        "follower_countries": ig.follower_countries(tok, acct["ig_id"]),
        "publishing_quota": ig.publishing_quota(tok, acct["ig_id"]),
        "by_language": avg_by("lang"),
        "by_hour_ist": avg_by("hour_ist"),
        "by_label": avg_by("label"),
        "videos": sorted(videos, key=lambda v: v["posted_at_ist"], reverse=True),
    }
    write_json(STATS / "summary.json", summary)
    hist = STATS / "followers.csv"
    day = str(now_utc().astimezone(tz).date())
    rows = hist.read_text().splitlines()[1:] if hist.exists() else []
    rows = [r for r in rows if r and not r.startswith(day + ",")]       # this job runs a few times a day
    rows.append(f"{day},{acct.get('followers_count')},{acct.get('media_count')}")
    hist.write_text("date,followers,media\n" + "\n".join(rows) + "\n")
    print(f"{len(videos)} videos, {acct.get('followers_count')} followers")


if __name__ == "__main__":
    main()
