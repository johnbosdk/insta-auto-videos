#!/usr/bin/env python3
"""Reply to new comments on NEW reels only (posted at or after config "reply_comments_since").
Older reels are never touched, not even read, outside --dry-run.

A short, friendly reply in the commenter's language, written by the free Gemini writer. Spam, abuse,
links, self-promotion and anything touchy get no reply. When Gemini is unavailable, plain praise gets a
short thank-you; everything else waits for the next run. Questions viewers ask are saved to
state/comment_ideas.json as topic ideas.

  python pipeline/comment_replies.py            # reply
  python pipeline/comment_replies.py --dry-run  # print what it would reply; posts nothing
"""
import argparse
import json
import os
import random
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import instagram as ig  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DONE = ROOT / "state" / "replied.json"
IDEAS = ROOT / "state" / "comment_ideas.json"
MAX_PER_RUN = 10
MAX_AGE = timedelta(days=3)

PRAISE = re.compile(r"^[\s\W]*(nice|good|great|wow|super|superb|awesome|amazing|osm|op|mast|badhiya|bdiya|zabardast|"
                    r"kamaal|shandar|informative|useful|thanks|thank you|thnx|👍|❤️|🔥|👏|😍|💯|🙏)+[\s\W!.]*$",
                    re.I)
THANKS = ["Shukriya! 🙏", "Bahut shukriya 😊", "Thank you! 🙌", "Dil se shukriya 🙏",
          "Shukriya, aise hi saath bane rahiye 😊", "Thank you! Kal phir ek naya raaz aayega 🔬"]

SYSTEM = """You reply to comments on a Hindi/Hinglish science-and-tech explainer channel on Instagram
("Its Ai Abhishek", bio: Science • Tech • Duniya ke raaz). Answer with JSON only:
{"reply": "<text>" or null, "question": "<the viewer's question in a few English words>" or null}

Rules for the reply:
- Same language and script as the comment (Hindi, Hinglish in Latin letters, or English). 4 to 20 words.
- Warm, natural, human; at most one emoji. Vary the wording; never sound like a template.
- If they ask about the reel's topic, answer in one short, accurate line. If unsure, say it's a good
  question and the channel may make a reel on it. Never guess numbers.
- Never ask them to like, share, comment, follow or subscribe. No links, no hashtags, no @mentions.
- Never argue. No politics, religion, caste, medical, legal or money advice.
- reply = null for spam, links, self-promotion, "check my page", abuse, hate, sexual or creepy comments,
  anything about real people or news events, or anything you are not sure is safe to answer.
- "question" = a topic the viewer wants explained, else null."""


def load(p, default):
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return default


def since():
    cfg = load(ROOT / "config.json", {})
    return datetime.fromisoformat(cfg.get("reply_comments_since", "2026-12-20T14:00:00+05:30"))


def ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z")


def new_reels(tok, iid, dry):
    media = ig.get(f"{iid}/media", tok, fields="id,timestamp,caption,media_product_type,permalink",
                   limit=12).get("data", [])
    now, start = datetime.now(timezone.utc), since()
    out = []
    for m in media:
        t = ts(m["timestamp"])
        if t >= start and now - t <= MAX_AGE:
            out.append(m)
        elif dry and len(out) < 2 and now - t <= timedelta(days=4):
            m["_old"] = True          # dry run only: read (never reply to) a recent older reel to test the pipeline
            out.append(m)
    return out


def comments(tok, mid):
    r = ig.get(f"{mid}/comments", tok, fields="id,text,username,timestamp,replies{username}", limit=50)
    return r.get("data", [])


def writer():
    key = os.environ.get("GEMINI_WRITER_KEY", "")
    if not key:
        return None
    try:
        from auto_writer import Gemini
        return Gemini(key)
    except Exception as e:  # noqa: BLE001
        print(f"gemini unavailable: {e}")
        return None


def quick_ask(gem, prompt):
    """One quick try per free model (the free tier is often busy): a reply can wait for the next run."""
    import urllib.error
    import urllib.request
    from auto_writer import GEMINI
    body = {"systemInstruction": {"parts": [{"text": SYSTEM}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.8}}
    for model in gem.models[:5]:
        req = urllib.request.Request(f"{GEMINI}/models/{model}:generateContent", data=json.dumps(body).encode(),
                                     method="POST", headers={"Content-Type": "application/json",
                                                             "x-goog-api-key": gem.key})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read().decode("utf-8"))
            parts = d["candidates"][0]["content"]["parts"]
            text = "".join(x.get("text", "") for x in parts if not x.get("thought"))
            return json.loads(re.sub(r"^```(json)?|```$", "", text.strip()).strip())
        except (urllib.error.URLError, TimeoutError, ConnectionError, KeyError, IndexError, ValueError) as e:
            print(f"gemini {model}: {str(e)[:80]}")
            time.sleep(4)
    raise RuntimeError("all free models busy")


def compose(gem, caption, text):
    if gem:
        try:
            r = quick_ask(gem, f"Reel caption:\n{(caption or '')[:400]}\n\nComment:\n{text}")
            reply = (r.get("reply") or "").strip() or None
            if reply and (re.search(r"https?://|www\.|@\w|#\w", reply)
                          or re.search(r"\b(follow|subscribe|like|share)\b", reply, re.I)
                          or len(reply.split()) > 24):
                reply = None
            return reply, r.get("question"), "gemini"
        except Exception as e:  # noqa: BLE001
            print(f"gemini failed: {str(e)[:160]}")
    if PRAISE.match(text or ""):
        return random.choice(THANKS), None, "thanks"
    return None, None, "wait"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    tok = ig.refresh_token()["token"]
    acct = ig.account(tok)
    iid, me = acct["ig_id"], (acct.get("username") or "").lower()
    done = set(load(DONE, []))
    ideas = load(IDEAS, [])
    reels = new_reels(tok, iid, a.dry_run)
    print(f"{len(reels)} reel(s) to check (new reels since {since().isoformat()})")
    gem, sent = None, 0
    for m in reels:
        for c in comments(tok, m["id"]):
            text, who = (c.get("text") or "").strip(), (c.get("username") or "").lower()
            mine = any((r.get("username") or "").lower() == me for r in (c.get("replies") or {}).get("data", []))
            if c["id"] in done or who == me or mine or not text:
                continue
            if sent >= MAX_PER_RUN:
                break
            if gem is None:
                gem = writer() or False
            reply, question, how = compose(gem or None, m.get("caption"), text)
            tag = "OLD REEL, read only" if m.get("_old") else m["timestamp"]
            print(f"[{tag}] comment: {text[:120]!r} -> {how}: {reply!r}")
            if question:
                ideas.append({"q": question, "at": c.get("timestamp"), "reel": m["id"]})
            if a.dry_run or m.get("_old"):
                continue
            if reply is None:
                if how != "wait":
                    done.add(c["id"])          # deliberately left unanswered (spam, touchy)
                continue
            ig.post(f"{c['id']}/replies", tok, message=reply)
            done.add(c["id"])
            sent += 1
            time.sleep(random.uniform(20, 45))  # unhurried, like a person
    if a.dry_run:                       # test the writer on sample comments; nothing is posted
        gem = writer()
        for text in ["Bahut badhiya jaankari 👍", "kya ye India me bhi hota hai?", "check my page for free followers 🔥",
                     "Why do planes leave white lines in the sky?", "fake hai ye sab"]:
            print(f"[sample] comment: {text!r} -> %s: %r" % compose(gem, "Cooking oil se jet fuel kaise banta hai", text)[2::-2])
    if not a.dry_run:
        DONE.write_text(json.dumps(sorted(done), indent=0))
        IDEAS.write_text(json.dumps(ideas[-300:], indent=1, ensure_ascii=False))
    print(f"replied to {sent} comment(s)")


if __name__ == "__main__":
    main()
