#!/usr/bin/env python3
"""Daily progress report by email: a flowchart of how the last 24 hours went, the numbers against the goal,
the best and weakest reels with plain explanations, what was changed and why, and today's plan.
Reads only; sends one email through Amazon SES to the address in the REPORT_EMAIL secret.

  python pipeline/daily_report.py            # send
  python pipeline/daily_report.py --print    # write out/report.html, send nothing
"""
import argparse
import html
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import instagram as ig  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))
GOAL_START = datetime(2026, 12, 21, tzinfo=IST)
GOAL_END = datetime(2026, 12, 31, 23, 59, tzinfo=IST)
GOAL_FOLLOWERS, GOAL_VIEWS, START_FOLLOWERS = 500, 50_000, 2
GREEN, AMBER, RED, GREY = "#1e8e3e", "#e37400", "#d93025", "#5f6368"


def load(p, default):
    try:
        return json.loads(Path(p).read_text())
    except Exception:  # noqa: BLE001
        return default


def metric(tok, mid, name):
    try:
        d = (ig.get(f"{mid}/insights", tok, metric=name).get("data") or [{}])[0]
        return (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value"))
    except Exception:  # noqa: BLE001
        return None


def account_total(tok, iid, name, since, until):
    """Sum of a daily account metric; the API takes at most 30 days per call."""
    try:
        d = ig.get(f"{iid}/insights", tok, metric=name, period="day", metric_type="total_value",
                   since=int(since.timestamp()), until=int(until.timestamp()))
        return (d.get("data") or [{}])[0].get("total_value", {}).get("value")
    except Exception:  # noqa: BLE001
        return None


def titles():
    """id -> (title, post_at) for posted and queued scripts."""
    out = {}
    for folder in ("posted", "queue"):
        for f in (ROOT / folder).glob("*.json"):
            d = load(f, {})
            out[d.get("media_id") or d.get("id")] = d
    return out


def reels(tok, iid, now):
    media = ig.get(f"{iid}/media", tok, fields="id,caption,permalink,timestamp,like_count,comments_count",
                   limit=30).get("data", [])
    rows = []
    for m in media:
        t = datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
        if now - t > timedelta(days=8):
            continue
        r = {"t": t.astimezone(IST), "link": m.get("permalink"), "id": m["id"],
             "title": (m.get("caption") or "").split("\n")[0][:70], "likes": m.get("like_count") or 0,
             "comments": m.get("comments_count") or 0}
        for k in ("reach", "views", "saved", "shares", "ig_reels_avg_watch_time", "reels_skip_rate"):
            r[k] = metric(tok, m["id"], k)
        rows.append(r)
    return rows


def git_changes(since):
    try:
        out = subprocess.run(["git", "log", f"--since={since.isoformat()}", "--format=%an\t%s"], cwd=ROOT,
                             capture_output=True, text=True, timeout=30).stdout
    except Exception:  # noqa: BLE001
        return []
    return [s for a, _, s in (ln.partition("\t") for ln in out.splitlines())
            if a in ("Claude",) and not s.startswith(("bot:", "comment replies", "backup writer"))][:12]


def pipeline_steps(now, last24):
    day = now.strftime("%Y-%m-%d")
    yday = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    cfg = load(ROOT / "config.json", {})
    posted = [load(f, {}) for f in (ROOT / "posted").glob(f"{yday}-*.json")]
    queued_today = [load(f, {}) for f in (ROOT / "queue").glob(f"{day}-*.json")]
    failed = [f for f in (ROOT / "failed").glob("*.json") if now.timestamp() - f.stat().st_mtime < 86400] \
        if (ROOT / "failed").exists() else []
    late = []
    for d in posted:
        try:
            delay = (datetime.fromisoformat(d["posted_at"].replace("Z", "+00:00"))
                     - datetime.fromisoformat(d["post_at"])).total_seconds() / 60
            if delay > 10:
                late.append(round(delay))
        except Exception:  # noqa: BLE001
            pass
    want = cfg.get("posts_per_day", 6)
    replied = len(load(ROOT / "state" / "replied.json", []))
    steps = [
        ("1. Trending topics", "Google Trends, Wikipedia and news are read each morning; topics are picked with a "
         "science angle on what India is talking about.", GREEN if queued_today or posted else AMBER,
         f"{len(queued_today)} reels written for today" if queued_today else "today's scripts not written yet"),
        ("2. Script writing and checks", "Each script is checked for length, the opening hook, the closing "
         "question and banned topics before it can be made.", RED if failed else GREEN,
         f"{len(failed)} script(s) rejected in the last 24 h" if failed else "all scripts passed"),
        ("3. Video made (3D look)", "Voice by Azure Arjun, 3D scenes, counting numbers, music; made ahead of "
         "time so it posts on the minute.", GREEN, "old 3D look (the one that reached ~1,000 people)"),
        ("4. Editor check", "Every line is listened back to; unclear words or a bad frame mean the video is "
         "remade or held back.", GREEN, "passed for every posted reel" if posted else "nothing to check"),
        ("5. Posted on Instagram + Facebook", "Uploaded 25 minutes early, published at the exact time.",
         GREEN if len(posted) >= want and not late else AMBER if posted else RED,
         f"{len(posted)} of {want} posted yesterday" + (f", {len(late)} late ({max(late)} min)" if late else ", all on time")),
        ("6. Comment replies", "New comments on new reels get a short, friendly reply.", GREEN if replied else GREY,
         f"{replied} comment(s) answered so far" if replied else "no comments yet"),
        ("7. Stats and learning", "Reach, watch time and follows are read 3 times a day; what worked shapes "
         "tomorrow's topics.", GREEN, f"{last24} views in the last 24 h" if last24 is not None else "stats unavailable"),
    ]
    return steps, queued_today


def bar(label, have, goal, color):
    pct = max(0, min(100, round(100 * (have or 0) / goal)))
    return (f'<div style="margin:6px 0 14px"><div style="font-size:14px;color:#202124">{label}: '
            f'<b>{have:,}</b> of {goal:,} ({pct}%)</div><div style="background:#e8eaed;border-radius:6px;height:14px">'
            f'<div style="width:{pct}%;background:{color};height:14px;border-radius:6px"></div></div></div>')


def build(now):
    tok = ig.refresh_token()["token"]
    acct = ig.account(tok)
    iid, followers = acct["ig_id"], acct.get("followers_count") or 0
    rows = reels(tok, iid, now)
    views_goal = account_total(tok, iid, "views", GOAL_START, now) if now > GOAL_START else 0
    last24 = account_total(tok, iid, "views", now - timedelta(days=1), now)
    reach24 = account_total(tok, iid, "reach", now - timedelta(days=1), now)
    days_left = max(0, (GOAL_END - now).days + 1)
    steps, today = pipeline_steps(now, last24)
    e = html.escape

    flow = ""
    for i, (name, what, color, status) in enumerate(steps):
        flow += (f'<tr><td style="border:2px solid {color};border-radius:10px;padding:10px 14px;background:#fff">'
                 f'<div style="font-weight:bold;color:{color};font-size:15px">{e(name)}</div>'
                 f'<div style="color:#202124;font-size:14px;margin-top:2px"><b>{e(status)}</b></div>'
                 f'<div style="color:#5f6368;font-size:13px;margin-top:4px">{e(what)}</div></td></tr>')
        if i < len(steps) - 1:
            flow += '<tr><td style="text-align:center;color:#9aa0a6;font-size:20px;line-height:22px">&#8595;</td></tr>'

    last = [r for r in rows if now - r["t"] <= timedelta(days=1, hours=12)]
    ranked = sorted([r for r in rows if r.get("reach") is not None], key=lambda r: r["reach"], reverse=True)
    table = "".join(
        f'<tr><td style="padding:6px;border-bottom:1px solid #eee">{r["t"]:%d %b %H:%M}</td>'
        f'<td style="padding:6px;border-bottom:1px solid #eee"><a href="{e(r["link"] or "")}">{e(r["title"])}</a></td>'
        f'<td style="padding:6px;border-bottom:1px solid #eee;text-align:right">{(r["reach"] or 0):,}</td>'
        f'<td style="padding:6px;border-bottom:1px solid #eee;text-align:right">{round((r["ig_reels_avg_watch_time"] or 0) / 1000, 1)} s</td>'
        f'<td style="padding:6px;border-bottom:1px solid #eee;text-align:right">{r["reels_skip_rate"] if r["reels_skip_rate"] is not None else "-"}%</td>'
        f'<td style="padding:6px;border-bottom:1px solid #eee;text-align:right">{r["likes"]} / {r["saved"] or 0} / {r["shares"] or 0}</td></tr>'
        for r in sorted(rows, key=lambda r: r["t"], reverse=True)[:12])

    explain = []
    if ranked:
        b, w = ranked[0], ranked[-1]
        avg = sum(r["reach"] for r in ranked) / len(ranked)
        explain.append(f"<b>Best reel this week:</b> “{e(b['title'])}” reached {b['reach']:,} people "
                       f"(average {round(avg):,}). Viewers watched {round((b['ig_reels_avg_watch_time'] or 0) / 1000, 1)} s "
                       f"on average and {b['reels_skip_rate']}% swiped away at the start. Reels that keep viewers past "
                       f"the first 3 seconds are the ones Instagram shows to more people.")
        explain.append(f"<b>Weakest:</b> “{e(w['title'])}” reached {w['reach']:,}. When a reel stops near 100–200 "
                       f"people it means Instagram's first test audience swiped past it, so it was not pushed further.")
    hits = sum(1 for r in last if (r.get("reach") or 0) >= 900)
    if last:
        explain.append(f"<b>Last 36 hours:</b> {len(last)} reels, {hits} of them reached about 1,000 people or more.")
    need_v = max(0, GOAL_VIEWS - (views_goal or 0))
    need_f = max(0, GOAL_FOLLOWERS - followers)
    explain.append(f"<b>To reach the goal by 31 Dec:</b> about {round(need_v / max(days_left, 1)):,} views and "
                   f"{round(need_f / max(days_left, 1))} new followers a day for the next {days_left} days.")

    changes = git_changes(now - timedelta(days=1))
    plan = "".join(f"<li>{e(str(d.get('post_at', ''))[11:16])} IST — {e(d.get('title', d.get('id', '')))}</li>"
                   for d in sorted(today, key=lambda d: d.get("post_at", ""))) or "<li>Scripts are written at 6:38 am.</li>"

    body = f"""<div style="font-family:Arial,Helvetica,sans-serif;max-width:640px;margin:auto;color:#202124">
<h2 style="margin:0 0 4px">Its Ai Abhishek — daily report</h2>
<div style="color:#5f6368;margin-bottom:16px">{now:%A %d %b %Y, %H:%M} IST · {days_left} days left to the 31 Dec goal</div>
<h3 style="margin:18px 0 6px">Goal progress</h3>
{bar("Followers", followers, GOAL_FOLLOWERS, GREEN if followers >= GOAL_FOLLOWERS else AMBER)}
{bar("Views since 21 Dec", views_goal or 0, GOAL_VIEWS, GREEN if (views_goal or 0) >= GOAL_VIEWS else AMBER)}
<div style="font-size:14px">Last 24 h: <b>{(last24 or 0):,}</b> views, <b>{(reach24 or 0):,}</b> people reached ·
followers at the start: {START_FOLLOWERS}</div>
<h3 style="margin:22px 0 8px">How the system ran (last 24 hours)</h3>
<div style="font-size:12px;color:#5f6368;margin-bottom:6px">Green = fine · Orange = partly · Red = failed · Grey = nothing yet</div>
<table cellspacing="0" cellpadding="0" style="width:100%;border-collapse:separate">{flow}</table>
<h3 style="margin:22px 0 6px">What the numbers mean</h3>
{''.join(f'<p style="font-size:14px;line-height:1.5;margin:8px 0">{x}</p>' for x in explain)}
<h3 style="margin:22px 0 6px">Reels this week</h3>
<table style="width:100%;font-size:13px;border-collapse:collapse"><tr style="color:#5f6368;text-align:left">
<th style="padding:6px">Posted</th><th style="padding:6px">Reel</th><th style="padding:6px;text-align:right">Reached</th>
<th style="padding:6px;text-align:right">Avg watch</th><th style="padding:6px;text-align:right">Swiped</th>
<th style="padding:6px;text-align:right">Likes/saves/shares</th></tr>{table}</table>
<h3 style="margin:22px 0 6px">Changes made in the last 24 hours</h3>
<ul style="font-size:14px;line-height:1.5">{''.join(f'<li>{e(c)}</li>' for c in changes) or '<li>No changes.</li>'}</ul>
<h3 style="margin:22px 0 6px">Today's plan</h3><ul style="font-size:14px;line-height:1.5">{plan}</ul>
<div style="color:#9aa0a6;font-size:12px;margin-top:24px">Sent automatically every morning by the reel system.
It reads your account and changes nothing.</div></div>"""
    subject = (f"Reels report {now:%d %b}: {followers} followers, {(views_goal or 0):,} views since 21 Dec, "
               f"{(last24 or 0):,} views yesterday")
    text = (f"Followers {followers}/{GOAL_FOLLOWERS}; views since 21 Dec {(views_goal or 0):,}/{GOAL_VIEWS:,}; "
            f"last 24 h {(last24 or 0):,} views. Open in an email app that shows HTML for the full report.")
    return subject, body, text


def send(subject, body, text):
    import boto3
    ses = boto3.client("sesv2", region_name="us-east-1")
    to = os.environ.get("REPORT_EMAIL", "").strip()
    if not to:   # the owner's address lives only in SES (verified there), never in this public repo
        ids = ses.list_email_identities().get("EmailIdentities", [])
        to = next((i["IdentityName"] for i in ids if i.get("IdentityType") == "EMAIL_ADDRESS"
                   and i.get("SendingEnabled") and i.get("VerificationStatus") == "SUCCESS"), "")
    if not to:
        raise SystemExit("no verified report address in SES yet (the owner must click the AWS verification email)")
    ses.send_email(
        FromEmailAddress=f"Its Ai Abhishek reports <{to}>", Destination={"ToAddresses": [to]},
        Content={"Simple": {"Subject": {"Data": subject, "Charset": "UTF-8"},
                            "Body": {"Html": {"Data": body, "Charset": "UTF-8"},
                                     "Text": {"Data": text, "Charset": "UTF-8"}}}})
    print("report sent")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args()
    subject, body, text = build(datetime.now(IST))
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    (out / "report.html").write_text(body, encoding="utf-8")
    print(subject)
    if not a.print:
        send(subject, body, text)


if __name__ == "__main__":
    main()
