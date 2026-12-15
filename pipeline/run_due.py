#!/usr/bin/env python3
"""Hourly job: post the next queued video whose time has come.

  --check     only report whether anything is due (stdlib only, prints due=true/false)
  --dry-run   render the next due video but do not post it
  --file X    render/post this script now, ignoring its time
"""
import argparse
import os
import shutil
import sys
import traceback
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (FAILED, OUT, POSTED, QUEUE, load_config, local_tz, now_utc,  # noqa: E402
                    parse_time, posted_records, read_json, write_json)


def gh_output(key, value):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a") as fh:
            fh.write(f"{key}={value}\n")
    print(f"{key}={value}")


def pick_due(cfg):
    """Return (script_path or None, reason)."""
    if cfg.get("paused"):
        return None, "paused in config.json"
    if not cfg.get("instagram_connected"):
        return None, "Instagram not connected yet"
    now = now_utc()
    tz = local_tz(cfg)
    recs = posted_records()
    today = now.astimezone(tz).date()
    done_today = [r for r in recs if parse_time(r["posted_at"]).astimezone(tz).date() == today]
    limit = min(cfg.get("max_posts_per_day", 10), 10)
    if len(done_today) >= limit:
        return None, f"daily limit reached ({len(done_today)}/{limit})"
    if recs:
        last = parse_time(recs[-1]["posted_at"])
        if now - last < timedelta(minutes=cfg.get("min_gap_minutes", 90)):
            return None, "too soon after the last post"
    due = []
    for p in sorted(QUEUE.glob("*.json")):
        try:
            s = read_json(p)
            t = parse_time(s["post_at"])
        except Exception:  # noqa: BLE001
            continue
        if t <= now:
            due.append((t, p))
    if not due:
        return None, "nothing due"
    due.sort()
    return due[0][1], "due"


def fail(path, script, reason):
    FAILED.mkdir(exist_ok=True)
    script["failed_reason"] = reason
    write_json(FAILED / path.name, script)
    path.unlink()
    print(f"moved to failed/: {reason}")


def build_caption(script, meta):
    cap = script["caption"].strip() + "\n\n" + " ".join(script["hashtags"])
    credits = meta.get("photo_credits") or []
    if credits:
        lines = [f"📷 {c['artist']}, {c['license']}" for c in credits[:6]]
        cap += "\n\nPhotos via Wikimedia Commons:\n" + "\n".join(lines)
    return cap[:2150]


def use_trial(cfg, acct, sid):
    """Post a share of videos as Trial Reels once the account qualifies."""
    tr = cfg.get("trial_reels", {})
    if not tr.get("enabled") or (acct.get("followers_count") or 0) < tr.get("min_followers", 1000):
        return False
    import hashlib
    return int(hashlib.sha1(sid.encode()).hexdigest()[:4], 16) / 0xFFFF < tr.get("share", 0.25)


def process(path, cfg, dry_run=False):
    from render import render  # heavy imports only when needed
    from validate import problems

    script = read_json(path)
    age = now_utc() - parse_time(script["post_at"])
    if not dry_run and age > timedelta(hours=cfg.get("stale_after_hours", 20)):
        return fail(path, script, "stale: trending topic is too old to post")
    issues = problems(script, path)
    if issues:
        return fail(path, script, "invalid: " + "; ".join(issues))

    meta = render(path, OUT)
    print(f"rendered {meta['video']} ({meta['duration']} s)")
    if dry_run:
        return
    import instagram as ig
    tok = ig.refresh_token()["token"]
    acct = ig.account(tok)
    caption = build_caption(script, meta)
    trial = use_trial(cfg, acct, script["id"])
    try:
        res = ig.publish_reel(tok, acct["ig_id"], OUT / meta["video"], caption, meta["thumb_offset_ms"],
                              trial=trial)
    except Exception as e:  # noqa: BLE001
        script["attempts"] = script.get("attempts", 0) + 1
        script["last_error"] = str(e)[:500]
        if script["attempts"] >= cfg.get("max_attempts", 3):
            return fail(path, script, f"publish failed {script['attempts']} times: {e}")
        write_json(path, script)
        raise
    rec = dict(script)
    rec.update(res)
    rec["posted_at"] = now_utc().isoformat()
    rec["duration"] = meta["duration"]
    rec["photo_credits"] = meta.get("photo_credits", [])
    rec.pop("last_error", None)
    write_json(POSTED / path.name, rec)
    path.unlink()
    print(f"posted {res.get('permalink')}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--file")
    a = ap.parse_args()
    cfg = load_config()
    if a.file:
        if a.dry_run:  # test render of any script file, nothing is moved or posted
            from render import render
            print(render(a.file, OUT))
        else:
            process(Path(a.file), cfg)
        return
    path, reason = pick_due(cfg)
    if a.check:
        gh_output("due", "true" if path else "false")
        print(reason)
        return
    if not path:
        print(reason)
        return
    try:
        process(path, cfg, dry_run=a.dry_run)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        sys.exit(1)
    finally:
        work = OUT / f"{path.stem}.work"
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
