"""Platform Guidelines + Legal & Claims Agents: checks on the words of every script, before it is made and again
before it is posted. Any problem blocks the post (the writer has to fix it).

Platform guidelines (Instagram and Facebook):
  - caption at most 2,200 characters, no repeated hashtags (validate.py allows 1-5 hashtags)
  - no engagement-bait or spam hashtags (#like4like, #followforfollow ...)
  - caption not a copy of a recent post's caption (spam signal)
  - never ask viewers to like, comment, share or tag (engagement bait), in the caption or the voice
Legal and claims:
  - no health or medical claims or cures, no "guaranteed" money or returns
  - no accusations against real people or brands (fraud, scam, cheat ...)
  - no paid promotion: this channel has no sponsors, so "sponsored", "use code", "link in bio" offers are blocked
"""
import difflib
import re

BAIT_TAGS = {"like4like", "likeforlike", "follow4follow", "followforfollow", "f4f", "l4l", "tagsforlikes",
             "followback", "likesforlikes", "comment4comment", "likeforlikes", "followme", "likeme",
             "instalike", "spam4spam", "s4s", "shoutout4shoutout"}
ENGAGEMENT_BAIT = re.compile(
    r"\b(like (karo|kare|karein|this|if)|comment (karo|kare|karein|below|if)|share (karo|kare|karein|with|this|if)|"
    r"tag (a|your|karo|kare|karein)|double tap|save this|send this to)\b|"
    r"लाइक कर|कमेंट कर|शेयर कर|टैग कर", re.I)
HEALTH = re.compile(   # claims and cures only, so science explainers that mention the body still pass
    r"\b(cure[sd]?|ilaaj|ilaj|guaranteed (results?|cure)|100 ?% (safe|effective)|doctor recommended|lose weight|"
    r"weight loss|immunity booster|detox|home remed(y|ies)|nuskha|miracle)\b|इलाज|नुस्खा|चमत्कारी", re.I)
MONEY = re.compile(
    r"\b(guaranteed (returns?|income|profit|money)|double (your|the) money|paisa double|risk[- ]free|"
    r"get rich|earn ₹?\s?\d[\d,]* (daily|per day|a day|monthly)|passive income|investment tips?|crypto|bitcoin|"
    r"betting|satta|lottery)\b|पैसा डबल", re.I)
ACCUSE = re.compile(r"\b(fraud|scam|scammer|cheat(ed|ing)?|chor|dhokebaaz|dhokha|liar|jhootha|jhoothe|corrupt)\b|"
                    r"धोखा|चोर|घोटाला|फ्रॉड", re.I)
PROMO = re.compile(r"\b(sponsored|paid partnership|use (my )?code|discount code|promo code|affiliate|link in bio|"
                   r"buy now|order now)\b", re.I)


def _texts(script):
    for i, sc in enumerate(script.get("scenes") or []):
        for k in ("say", "say_roman", "show"):
            if sc.get(k):
                yield f"scene {i} {k}", str(sc[k])
        for c in sc.get("callouts") or []:
            for k in ("title", "text"):
                if c.get(k):
                    yield f"scene {i} label", str(c[k])
    for k in ("title", "caption"):
        if script.get(k):
            yield k, str(script[k])


def problems(script, recent_captions=()):
    out = []
    cap = str(script.get("caption") or "")
    tags = [str(t).lower().lstrip("#") for t in (script.get("hashtags") or [])]
    full = cap + "\n\n" + " ".join("#" + t for t in tags)
    if len(full) > 2200:
        out.append(f"caption with hashtags is {len(full)} characters (Instagram allows 2,200)")
    if len(set(tags)) != len(tags):
        out.append("a hashtag is repeated")
    bad = sorted(set(tags) & BAIT_TAGS)
    if bad:
        out.append("spam / engagement-bait hashtags: " + ", ".join("#" + t for t in bad))
    for old in recent_captions:
        if old and difflib.SequenceMatcher(None, cap[:400], str(old)[:400]).ratio() > 0.85:
            out.append("caption is almost the same as a recent post's caption")
            break
    for where, text in _texts(script):
        for name, rx in (("engagement bait", ENGAGEMENT_BAIT), ("health or medical claim", HEALTH),
                         ("money promise or gambling", MONEY), ("accusation against someone", ACCUSE),
                         ("paid promotion", PROMO)):
            m = rx.search(text)
            if m:
                out.append(f"{where}: {name} ('{m.group(0)}')")
    return out
