"""Hook Writer Agent: the first 2-3 seconds decide whether people keep watching.

For every script the writer (Claude each morning, or the Gemini backup writer) writes about 10 hook options,
scores them, and keeps the best as scene 1 ("say" spoken, "show" on screen). The options are saved in the
script as "hook_options" so the choice can be checked and, later, learned from (which styles keep viewers).

score() is the shared rulebook. It rewards what keeps people watching on similar channels (a question or
"what if", a concrete number, a short line that can be said in under 3 seconds, a short on-screen text) and
rejects clickbait and engagement bait outright (Instagram and Facebook stop recommending accounts that use it).
"""
import re

STYLES = ["what if ...?", "how is ... built / done?", "is it dangerous if ...?", "a striking number",
          "something everyone sees but nobody notices", "why does ... ?", "myth vs fact"]

CURIOUS = re.compile(r"(\?|\b(kyun|kyu|kaise|kya hoga|agar|kitna|kitne|kaun|kab|kahan|what if|why|how|which|"
                     r"who|when|where)\b|क्यों|कैसे|क्या होगा|अगर|कितन|कौन|कब|कहाँ)", re.I)
NUMBER = re.compile(r"(\d|\b(hazaar|hazar|lakh|crore|sau|dugna|aadha|million|billion|thousand|hundred|double|"
                    r"half)\b|हज़ार|हजार|लाख|करोड़|सौ|दुगना|आधा)", re.I)
MATHY = re.compile(r"\^|\d\s*[x×]\s*10|\be[+-]?\d|to the power|ki power|की पावर|घात", re.I)   # hard to take in at 3 s
VAGUE = re.compile(r"\b(something|kuch|ek cheez|thing|stuff)\b|कुछ|एक चीज़", re.I)
# clickbait and engagement bait: never allowed in a hook
BAIT = re.compile(r"\b(comment|share|like (karo|kare|this)|follow|subscribe|stop scrolling|you won.?t believe|"
                  r"shocking|shocked|100 ?%|guaranteed|viral|must watch|watch till|end tak dekh|last tak dekh|"
                  r"miss mat|don.?t miss)\b|कमेंट|शेयर|लाइक|फ़ॉलो|फॉलो|सब्सक्राइब|अंत तक देख", re.I)
TAG = re.compile(r"\[[^\]]*\]|<[^>]*>")


def words(text):
    return TAG.sub(" ", str(text or "")).replace("*", "").split()


def score(say, show=""):
    """0-10 for a hook (spoken line, on-screen text), with the reasons. 0 means not allowed."""
    say_t, show_t = " ".join(words(say)), " ".join(words(show))
    why = []
    if BAIT.search(say_t) or BAIT.search(show_t):
        return 0, ["clickbait or engagement bait"]
    n = len(say_t.split())
    pts = 0
    if 0 < n <= 14:
        pts += 3
    elif n <= 18:
        pts += 1
        why.append(f"a bit long ({n} words; aim for 14 or fewer)")
    else:
        why.append(f"too long ({n} words)")
    if CURIOUS.search(say_t) or CURIOUS.search(show_t):
        pts += 3
    else:
        why.append("no question or curiosity gap")
    if NUMBER.search(say_t) or NUMBER.search(show_t):
        pts += 2
    if VAGUE.search(say_t):
        pts -= 1
        why.append("vague word")
    if MATHY.search(say_t) or MATHY.search(show_t):
        pts -= 4
        why.append("maths notation (10^19, 'to the power'): use an everyday comparison instead")
    sw = len(show_t.split())
    if 2 <= sw <= 6:
        pts += 2
    elif show_t:
        why.append(f"on-screen hook has {sw} words (2-6)")
    return max(0, min(10, pts)), why


def problems(script):
    """Writer-time checks (validate.py): the Hook Writer step was done and the chosen hook is allowed."""
    out = []
    sc = (script.get("scenes") or [{}])[0]
    s, why = score(sc.get("say", ""), sc.get("show", ""))
    if s == 0:
        out.append("hook: " + "; ".join(why))
    elif s < 5:
        out.append(f"hook too weak (score {s}/10: {'; '.join(why)})")
    opts = script.get("hook_options")
    if not isinstance(opts, list) or len(opts) < 5:
        out.append("hook_options: list the hook options you considered (at least 5), each with say, show and score")
    return out
