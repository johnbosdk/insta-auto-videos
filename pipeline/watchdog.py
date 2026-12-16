#!/usr/bin/env python3
"""Watchdog Agent: notices when something breaks and tells the owner, so the channel can run unattended.

Every hour it checks:
  - Meta connection: Instagram and the Facebook Page still accept the key (catches blocks like
    "API access blocked" / developer account confirmation)
  - posts: a queued video more than 45 minutes late, a video the Editor Agent rejected, a video moved to failed/
  - timer: the posting job actually ran in the last 75 minutes (AWS timer or GitHub's own)
  - scripts: by 08:30 India time there are scripts for today
  - reach: a reel at least a day old with under a quarter of the channel's usual views
On Mondays it also writes a weekly report.

Alerts are GitHub issues in this repository labelled "watchdog": GitHub emails the repository owner about
every new one. Each problem has one issue: repeats add a comment at most once a day, and the issue closes
itself when the problem is gone.

  python pipeline/watchdog.py            run all checks, open/close issues
  python pipeline/watchdog.py --dry-run  only print what it would report
"""
import argparse
import json
import os
import statistics
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import QUEUE, load_config, now_utc, parse_time, posted_records, read_json  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPO = os.environ.get("GITHUB_REPOSITORY", "johnbosdk/insta-auto-videos")
API = "https://api.github.com"
IST = timezone(timedelta(hours=5, minutes=30))
LABEL = "watchdog"


def gh(method, path, **kw):
    tok = os.environ["GITHUB_TOKEN"]
    r = requests.request(method, f"{API}{path}", timeout=30, headers={
        "Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"}, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"GitHub {method} {path} -> {r.status_code}: {r.text[:200]}")
    return r.json() if r.text else {}


# ------------------------------------------------------------------ checks (each returns {key: (title, body)})
def check_meta(cfg):
    found = {}
    if not os.environ.get("IG_ACCESS_TOKEN"):
        return found
    try:
        import instagram as ig
        tok = ig.refresh_token()["token"]
        acct = ig.account(tok)
        print(f"meta: Instagram OK (@{acct.get('username')}, {acct.get('followers_count')} followers)")
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        hint = ("Meta wants the developer account confirmed: open developers.facebook.com while signed in to "
                "Facebook as the app's owner and finish **Confirm Account**." if "blocked" in msg.lower() else
                "The Instagram key may have expired or lost a permission.")
        found["meta-instagram"] = ("Instagram connection is failing: posts can't go out",
                                   f"{hint}\n\nError: `{msg[:400]}`")
    try:
        import facebook
        if os.environ.get("FB_PAGE_TOKEN") and facebook.check(cfg, log=print) is None:
            found["meta-facebook"] = ("Facebook Page connection is failing",
                                      "The Facebook Page key no longer works, so reels won't be copied to the Page.")
    except Exception as e:  # noqa: BLE001
        found["meta-facebook"] = ("Facebook Page connection is failing", f"Error: `{str(e)[:400]}`")
    return found


def check_posts(now):
    found = {}
    for p in sorted(QUEUE.glob("*.json")):
        try:
            s = read_json(p)
            late = now - parse_time(s["post_at"])
        except Exception:  # noqa: BLE001
            continue
        if late > timedelta(minutes=45):
            found[f"late-{s['id']}"] = (f"Video {s['id']} is {int(late.total_seconds() // 60)} minutes late",
                                        f"It was due at {parse_time(s['post_at']).astimezone(IST):%H:%M} India time."
                                        + (f"\n\nLast error: `{s['last_error'][:400]}`" if s.get("last_error") else ""))
        elif s.get("last_error", "").startswith("editor:"):
            found[f"editor-{s['id']}"] = (f"The Editor Agent rejected video {s['id']}",
                                          f"It will try again; after 3 tries the video is set aside.\n\n`{s['last_error'][:400]}`")
    for p in sorted((ROOT / "failed").glob("*.json")):
        s = read_json(p)
        if s.get("failed_at") and now - parse_time(s["failed_at"]) < timedelta(days=2):
            found[f"failed-{s.get('id', p.stem)}"] = (f"Video {s.get('id', p.stem)} could not be posted",
                                                      f"Reason: `{str(s.get('failed_reason') or s.get('last_error') or '?')[:400]}`")
    return found


def check_timer(now):
    try:
        runs = gh("GET", f"/repos/{REPO}/actions/workflows/post.yml/runs", params={"per_page": 10}).get("workflow_runs", [])
    except Exception as e:  # noqa: BLE001
        print(f"timer check skipped: {e}")
        return {}
    last = max((parse_time(r["created_at"]) for r in runs), default=None)
    if last is None or now - last > timedelta(minutes=75):
        return {"timer": ("The posting timer seems to have stopped",
                          "The posting job hasn't run in over 75 minutes. The AWS timer starts it every 15 minutes "
                          "with a GitHub key; if that key expired, create a new one (Actions: read and write, this "
                          "repository only) and paste it into AWS Parameter Store `/insta-auto-videos/github-token`.")}
    return {}


def check_scripts(now):
    local = now.astimezone(IST)
    if local.hour < 8 or (local.hour == 8 and local.minute < 30):
        return {}
    today = f"{local:%Y-%m-%d}"
    queued = [p for p in QUEUE.glob(f"{today}-*.json")]
    posted = [r for r in posted_records() if str(r.get("id", "")).startswith(today)]
    if not queued and not posted:
        return {"scripts": ("No videos are planned for today",
                            "Neither the morning writer nor the backup writer has queued any script for today.")}
    return {}


def check_reach(now):
    """A reach problem is the last 3 reels (a day old or more) together far below the channel's usual,
    not one weak reel."""
    try:
        vids = json.loads((ROOT / "stats" / "summary.json").read_text()).get("videos", [])
    except Exception:  # noqa: BLE001
        return {}
    rows = []
    for v in vids:
        n = v.get("views") or v.get("plays")
        try:
            t = datetime.strptime(v["posted_at_ist"], "%Y-%m-%d %H:%M").replace(tzinfo=IST)
        except Exception:  # noqa: BLE001
            continue
        if isinstance(n, (int, float)) and now - t > timedelta(days=1):
            rows.append((t, n, v))
    rows.sort(key=lambda r: r[0])
    if len(rows) < 8:
        return {}
    recent = statistics.median(n for _, n, _ in rows[-3:])
    usual = statistics.median(n for _, n, _ in rows[:-3])
    if usual and recent < usual / 4:
        return {"reach": ("Reach dropped on recent reels",
                          f"The last 3 reels have about {recent:,.0f} views each; the channel usually gets about "
                          f"{usual:,.0f}. Check **Account Status** in the Instagram app (Settings → Account Status) "
                          "to see whether anything is marked as not recommendable.")}
    return {}


def weekly_report(now):
    recs = [r for r in posted_records() if now - parse_time(r["posted_at"]) < timedelta(days=7)]
    lines = [f"**Posted this week:** {len(recs)} videos"]
    try:
        summ = json.loads((ROOT / "stats" / "summary.json").read_text())
        acct = summ.get("account", {})
        lines.append(f"**Followers:** {acct.get('followers_count')}")
        vids = [v for v in summ.get("videos", []) if v.get("views") is not None]
        if vids:
            best = max(vids, key=lambda v: v["views"])
            worst = min(vids, key=lambda v: v["views"])
            lines.append(f"**Total views:** {sum(v['views'] for v in vids):,}")
            lines.append(f"**Best:** {best.get('title')} — {best['views']:,} views ({best.get('permalink')})")
            lines.append(f"**Weakest:** {worst.get('title')} — {worst['views']:,} views")
    except Exception:  # noqa: BLE001
        pass
    cats = [r.get("category") for r in recs]
    if cats:
        lines.append("**Subjects:** " + ", ".join(f"{c} ×{cats.count(c)}" for c in sorted(set(cats), key=cats.count, reverse=True)))
    return f"Weekly report, week ending {now.astimezone(IST):%d %b %Y}", "\n".join(lines)


# ------------------------------------------------------------------ issues
def sync(found, dry):
    if dry:
        for k, (t, b) in found.items():
            print(f"WOULD ALERT [{k}] {t}\n   {b[:300]}")
        return
    try:
        gh("POST", f"/repos/{REPO}/labels", json={"name": LABEL, "color": "d73a4a", "description": "Watchdog alerts"})
    except Exception:  # noqa: BLE001
        pass
    open_issues = gh("GET", f"/repos/{REPO}/issues", params={"labels": LABEL, "state": "open", "per_page": 100})
    by_key = {}
    for i in open_issues:
        b = i.get("body") or ""
        if "<!-- key:" in b:
            by_key[b.split("<!-- key:")[1].split("-->")[0].strip()] = i
    for k, (title, body) in found.items():
        if k in by_key:
            i = by_key[k]
            if now_utc() - parse_time(i["updated_at"]) > timedelta(hours=24):
                gh("POST", f"/repos/{REPO}/issues/{i['number']}/comments", json={"body": "Still happening.\n\n" + body})
            print(f"still open #{i['number']}: {title}")
        else:
            i = gh("POST", f"/repos/{REPO}/issues", json={"title": f"⚠️ {title}", "labels": [LABEL],
                                                          "body": f"{body}\n\n_Found by the Watchdog Agent._\n<!-- key: {k} -->"})
            print(f"opened #{i['number']}: {title}")
    for k, i in by_key.items():
        if k not in found and not k.startswith("weekly"):
            gh("POST", f"/repos/{REPO}/issues/{i['number']}/comments", json={"body": "✅ Resolved: this check passes now."})
            gh("PATCH", f"/repos/{REPO}/issues/{i['number']}", json={"state": "closed"})
            print(f"closed #{i['number']}: resolved")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--weekly", action="store_true", help="also write the weekly report now")
    a = ap.parse_args()
    cfg = load_config()
    now = now_utc()
    found = {}
    if not cfg.get("paused"):
        for fn in (lambda: check_meta(cfg), lambda: check_posts(now), lambda: check_timer(now),
                   lambda: check_scripts(now), lambda: check_reach(now)):
            try:
                found.update(fn())
            except Exception as e:  # noqa: BLE001
                print(f"a check failed to run: {e}")
    else:
        print("posting is paused in config.json: only reporting that")
        found["paused"] = ("Posting is paused", "config.json has \"paused\": true, so nothing is being posted.")
    print(f"watchdog: {len(found)} problem(s)")
    sync(found, a.dry_run)
    local = now.astimezone(IST)
    if a.weekly or (local.weekday() == 0 and local.hour == 9):
        title, body = weekly_report(now)
        if a.dry_run:
            print(f"WOULD POST REPORT: {title}\n{body}")
        else:
            olds = [i for i in gh("GET", f"/repos/{REPO}/issues", params={"labels": LABEL, "state": "open", "per_page": 100})
                    if "<!-- key: weekly -->" in (i.get("body") or "")]
            if any(now - parse_time(i["created_at"]) < timedelta(hours=20) for i in olds) and not a.weekly:
                print("weekly report already written today")
                return
            for i in olds:                                   # last week's report: done
                gh("PATCH", f"/repos/{REPO}/issues/{i['number']}", json={"state": "closed"})
            i = gh("POST", f"/repos/{REPO}/issues", json={"title": f"📊 {title}", "labels": [LABEL],
                                                          "body": body + "\n\n<!-- key: weekly -->"})
            print(f"weekly report #{i['number']}")


if __name__ == "__main__":
    main()
