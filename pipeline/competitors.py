#!/usr/bin/env python3
"""Competitor Agent: what is working for similar channels right now.

Reads the public reels of the accounts in config.json "competitors" through Instagram's Business Discovery
API (their views, likes, comments and captions), ranks the reels that did best for their channel size, and
writes stats/competitors.json. The script writers read it for hook styles and topic ideas only: never copy
another creator's title, script or visuals (Instagram demotes unoriginal content).

  python pipeline/competitors.py            fetch and save
  python pipeline/competitors.py --print    also print the top hooks
"""
import argparse
import json
import re
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import instagram as ig  # noqa: E402
from common import load_config, now_utc, parse_time  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "stats" / "competitors.json"
FIELDS = ("username,name,followers_count,media_count,"
          "media.limit(30){caption,like_count,comments_count,timestamp,permalink,media_product_type,view_count}")


def hook_of(caption):
    """The caption's first line, without hashtags or mentions: usually the reel's hook."""
    first = (caption or "").strip().splitlines()[0] if (caption or "").strip() else ""
    first = re.sub(r"[#@][\w.]+", "", first)
    return re.sub(r"\s{2,}", " ", first).strip()[:160]


# topics this channel never covers (health, deaths, drugs...) in English, Hinglish and Hindi, and non-hooks
NOT_FOR_US = re.compile(
    r"(marte|maut|mar gaye|mrityu|death|die[sd]?\b|surgery|operation|hospital|cancer|disease|bimari|bimaari|"
    r"dawa|dawai|medicine|tablet|baal|hair|addiction|drug|nasha|zeher|poison|tetanus|virus|infection|doctor|"
    r"मौत|मरते|सर्जरी|बीमारी|दवा|नशा|ज़हर|watch till the end|follow|link in bio)", re.I)


def top_hooks(n=10, max_age_days=7, block=None):
    """Hooks of the best recent competitor reels, for the writers (empty if the file is missing or old)."""
    try:
        d = json.loads(OUT.read_text(encoding="utf-8"))
        if now_utc() - parse_time(d["updated_at"]) > timedelta(days=max_age_days):
            return []
    except Exception:  # noqa: BLE001
        return []
    hooks = [r["hook"] for r in d.get("top_reels", []) if r.get("hook")]
    hooks = [h for h in hooks if len(h.split()) >= 4 and not NOT_FOR_US.search(h)
             and (block is None or not block.search(h))]
    return hooks[:n]


def fetch(tok, ig_id, username):
    d = ig.get(ig_id, tok, fields=f"business_discovery.username({username}){{{FIELDS}}}")
    bd = d.get("business_discovery", {})
    media = (bd.get("media") or {}).get("data", [])
    return bd, media


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    names = cfg.get("competitors") or []
    if not names:
        sys.exit("no competitors listed in config.json")
    tok = ig.refresh_token()["token"]
    me = ig.account(tok)
    cutoff = now_utc() - timedelta(days=cfg.get("competitor_days", 45))
    accounts, reels, errors = [], [], {}
    for name in names:
        try:
            bd, media = fetch(tok, me["ig_id"], name)
        except Exception as e:  # noqa: BLE001
            errors[name] = str(e)[:300]
            print(f"@{name}: {errors[name]}")
            continue
        followers = bd.get("followers_count") or 0
        mine = []
        for m in media:
            if m.get("media_product_type") != "REELS" or not m.get("timestamp"):
                continue
            if parse_time(m["timestamp"]) < cutoff:
                continue
            views = m.get("view_count") or 0
            likes, comments = m.get("like_count") or 0, m.get("comments_count") or 0
            mine.append({"account": name, "followers": followers, "hook": hook_of(m.get("caption")),
                         "views": views, "likes": likes, "comments": comments,
                         "posted": m["timestamp"][:10], "permalink": m.get("permalink")})
        # how well a reel did for its own channel: views (or likes when views are hidden) against the
        # channel's typical reel, so a small channel's breakout counts as much as a big channel's hit
        key = "views" if any(r["views"] for r in mine) else "likes"
        typical = sorted(r[key] for r in mine)[len(mine) // 2] if mine else 0
        for r in mine:
            r["vs_usual"] = round(r[key] / typical, 2) if typical else None
        reels += mine
        accounts.append({"username": name, "followers": followers, "reels_checked": len(mine),
                         "typical_" + key: typical})
        print(f"@{name}: {followers:,} followers, {len(mine)} recent reels, typical {key} {typical:,}")
    seen, unique = set(), []
    for r in sorted(reels, key=lambda r: (r["vs_usual"] or 0, r["views"] or r["likes"]), reverse=True):
        k = (r["account"], r["hook"].lower())
        if r["hook"] and k not in seen:              # the same reel posted twice counts once
            seen.add(k)
            unique.append(r)
    top = unique[:20]
    out = {"updated_at": now_utc().isoformat(), "accounts": accounts, "errors": errors,
           "note": "Inspiration only: hook styles and topic ideas. Never copy titles, scripts or visuals.",
           "top_reels": top}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"saved {len(top)} top reels from {len(accounts)} accounts to {OUT.relative_to(ROOT)}")
    if a.print:
        for r in top:
            print(f"  {r['vs_usual']}x  {r['views']:>9,} views  @{r['account']}: {r['hook']}")
    if not accounts:
        sys.exit("no competitor could be read")


if __name__ == "__main__":
    main()
