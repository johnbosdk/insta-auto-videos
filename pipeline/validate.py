#!/usr/bin/env python3
"""Check scripts before they are queued or rendered.

Usage: python pipeline/validate.py [files...]   (default: every queue/*.json)
Exit code 1 if any script has problems.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import POSTED, QUEUE, parse_time, posted_records, read_json  # noqa: E402

LANGS = {"en", "hi", "hinglish"}
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
# explicit engagement requests (engagement bait), in English, Hinglish and Hindi
BAIT = re.compile(
    r"\b(send|share|forward|tag)\s+(this|it|ye|isse|isko|a friend|someone|your|apne|kisi)"
    r"|\b(comment|comments)\s+(below|karo|kare|karein|kijiye|mein|me|down)\b|\btell me in the comments"
    r"|\b(drop|leave)\s+a\s+comment|\bfollow\s+(me|us|for|karo|kare|karein|kijiye|@)|\blike\s+(this|karo|kare|if)\b"
    r"|\bsave\s+(this|it|karo|kar lo)\b|\blink in bio\b|\b(share|bhejo|bhej do)\s*karo?\b"
    r"|\b(ko|sabko|sab ko)\s+bhej(o|\s*do|ein|iye)\b"
    r"|शेयर कर|कमेंट कर|फ़?फॉलो कर|फ़ॉलो कर|लाइक कर|भेज(ें|ो| दो)|टैग कर|सेव कर", re.I)
# delivery tags ([short pause], <breath>) are not words; same pattern as tts.TAG
TAG = re.compile(r"\[[^\]]{1,40}\]|<(?:breath|short pause|long pause|pause|sigh|laugh|chuckle|gasp)>", re.I)


ANIM_KEYS = {"id", "from", "to", "ease", "loop", "move", "path", "rotate", "spin", "scale", "fade",
             "bob", "shake", "enter", "exit", "exit_at", "pivot", "draw_time"}


def top_level_ids(svg):
    import xml.etree.ElementTree as ET
    try:
        root = ET.fromstring(svg)
    except ET.ParseError:
        return set()
    return {el.get("id") for el in root if el.get("id")}


def three_problems(code):
    """3D scene code must be a self-contained build() using only THREE and the kit."""
    out = []
    if len(code) > 60_000:
        out.append("3D code is larger than 60 KB, simplify it")
    if "export default" not in code:
        out.append("3D code must 'export default function build({THREE, kit, params}) {...}'")
    low = code.lower()
    for bad in ("fetch(", "xmlhttprequest", "import(", "import ", "<script", "http://", "https://", "eval(",
                "new function", "localstorage", "websocket", "textureloader", "gltfloader"):
        if bad in low:
            out.append(f"3D code must not use '{bad.strip()}': build everything from THREE + kit")
            break
    return out


def svg_problems(svg):
    """Drawings must be self-contained originals: no outside images, links or scripts."""
    import xml.etree.ElementTree as ET
    out = []
    if len(svg) > 80_000:
        out.append("svg is larger than 80 KB, simplify it")
    if 'viewBox="0 0 1080 1920"' not in svg:
        out.append('svg needs viewBox="0 0 1080 1920"')
    low = svg.lower()
    if "<image" in low or "<script" in low or "<foreignobject" in low or re.search(r'href\s*=\s*["\'](?!#)', low) \
            or "url(http" in low or "@import" in low:
        out.append("svg must not embed images, scripts, fonts or links (draw everything yourself)")
    try:
        ET.fromstring(svg)
    except ET.ParseError as e:
        out.append(f"svg is not valid XML: {e}")
    return out


# subject areas: every post must be in a different one from the 2 posts before it
# 18 Dec 2026: the user chose to match the bio ("Science • Tech • Duniya ke raaz"): no sport, money, food or news.
CATEGORIES = {"space", "science", "tech", "transport", "nature", "places", "everyday"}


def variety_problems():
    """{queue file: [issue]} when a script repeats the subject area of one of the 2 posts before it."""
    seq = []
    for r in sorted((read_json(f) for f in POSTED.glob("*.json")), key=lambda r: r.get("posted_at", "")):
        if r.get("category"):
            seq.append(("posted " + r.get("id", ""), r["category"]))
    queued = []
    for f in QUEUE.glob("*.json"):
        try:
            s = read_json(f)
            queued.append((parse_time(s["post_at"]), str(f), s.get("category")))
        except Exception:  # noqa: BLE001
            continue
    out = {}
    for _, f, cat in sorted(queued):
        prev = [c for _, c in seq[-2:]]
        if cat and cat in prev:
            out.setdefault(f, []).append(f"category '{cat}' repeats one of the 2 posts before it ({', '.join(prev)}): "
                                         "pick a different subject area")
        seq.append((f, cat))
    return out


def problems(script, path=None):
    p = []
    if script.get("category") not in CATEGORIES:
        p.append(f"category must be one of {sorted(CATEGORIES)}")
    sid = script.get("id", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{3,80}", sid):
        p.append("id must be lowercase letters, digits and dashes")
    if path and Path(path).stem != sid:
        p.append(f"file name must be {sid}.json")
    if (POSTED / f"{sid}.json").exists():
        p.append("this id was already posted")
    if script.get("lang") not in LANGS:
        p.append(f"lang must be one of {sorted(LANGS)}")
    try:
        parse_time(script.get("post_at", ""))
    except Exception as e:  # noqa: BLE001
        p.append(f"post_at: {e}")
    scenes = script.get("scenes") or []
    if not 5 <= len(scenes) <= 14:
        p.append("needs 5-14 scenes")
    total = 0
    for i, sc in enumerate(scenes, 1):
        say, show = sc.get("say", ""), sc.get("show", "")
        n = len(TAG.sub(" ", say).split())
        total += n
        if not 3 <= n <= 45:
            p.append(f"scene {i}: 'say' should be 3-45 words (has {n})")
        if not show or len(show.replace("*", "")) > 60:
            p.append(f"scene {i}: 'show' must be 1-60 characters")
        if re.search(r"[{}\\]", say + show):
            p.append(f"scene {i}: no braces or backslashes")
        if i == 1 and n > 16:
            p.append("scene 1 (the hook) must be 16 words or fewer")
        if sc.get("big") and (not isinstance(sc["big"], str) or len(sc["big"]) > 18):
            p.append(f"scene {i}: 'big' is one short number, time or date (18 characters at most)")
        for k in ("image", "image_query", "video", "video_query", "sfx", "badge", "emoji"):
            if k in sc and not isinstance(sc[k], str):
                p.append(f"scene {i}: {k} must be text")
    if scenes and str(script.get("post_at", "")) >= "2026-12-19" and "?" not in TAG.sub(" ", scenes[-1].get("say", "")):
        p.append("the last scene must ask the viewer one genuine question (ending with ?) about their own life, "
                 "city or guess")
    if scenes and not 55 <= total <= 160:     # 25 Dec 2026: realistic reels are 45-60 s (140-160 words, blender/WRITER.md)
        p.append(f"narration should total 55-160 words (has {total})")
    visual = sum(1 for sc in scenes if sc.get("image") or sc.get("image_query") or sc.get("svg")
                 or sc.get("three") or "same_as" in sc or sc.get("video") or sc.get("video_query"))
    if scenes and visual < len(scenes) / 2:
        p.append("give at least half the scenes a drawing (svg / same_as), a photo (image / image_query) "
                 "or a clip (video / video_query)")
    sfx = [(i, sc["sfx"]) for i, sc in enumerate(scenes, 1) if sc.get("sfx")]
    if sfx:
        AMBIENCE_S = 8.0   # same rule as render.py: this long or longer is a background
        cat = {}
        for line in (Path(__file__).resolve().parent.parent / "assets" / "sfx-catalogue.txt").read_text(encoding="utf-8").splitlines():
            m = re.match(r"^(\S+/\S+)\s+([\d.]+) s\s+", line)
            if m:
                cat[m.group(1)] = (float(m.group(2)),)
        for i, sid in sfx:
            if sid not in cat:
                p.append(f"scene {i}: sfx '{sid}' is not an id in assets/sfx-catalogue.txt")
        if len(sfx) > 3:
            p.append(f"{len(sfx)} sound effects: use them only where they matter (3 at most, most videos 0-2)")
        moments = [sid for _, sid in sfx if sid in cat and cat[sid][0] < AMBIENCE_S]
        if len(moments) > 1:
            p.append(f"{len(moments)} moment sounds ({', '.join(moments)}): keep one, for the big reveal")
    for i, sc in enumerate(scenes, 1):
        if (sc.get("video") or sc.get("video_query")) and (sc.get("three") or sc.get("svg")):
            p.append(f"scene {i}: a clip scene can't also have its own 3D world or a drawing (use same_as as the fallback)")
        if sc.get("video") and not re.match(r"^(pixabay:\d+|nasa:\S+|File:.+\.(webm|ogv|ogg|mp4))$", sc["video"]):
            p.append(f"scene {i}: 'video' must be pixabay:<id>, nasa:<id> or File:<name>.webm/.ogv/.mp4")
    for i, sc in enumerate(scenes, 1):
        if script.get("lang") == "hinglish":
            if not sc.get("say_roman"):
                p.append(f"scene {i}: Hinglish needs 'say_roman' (Roman-script captions)")
            if not DEVANAGARI.search(sc.get("say", "")):
                p.append(f"scene {i}: Hinglish 'say' must be written in Devanagari for the voice")
        if "same_as" in sc:
            ref = sc["same_as"]
            if not isinstance(ref, int) or not 0 <= ref < i - 1 or not (
                    scenes[ref].get("svg") or scenes[ref].get("three") or "same_as" in scenes[ref]):
                p.append(f"scene {i}: same_as must point to an earlier scene that has a drawing or 3D scene")
        code = sc.get("three")
        if code:
            p += [f"scene {i}: {m}" for m in three_problems(code)]
        for co in sc.get("callouts") or []:
            is3d = bool(code) or ("same_as" in sc and isinstance(sc["same_as"], int)
                                  and 0 <= sc["same_as"] < len(scenes) and scenes[sc["same_as"]].get("three"))
            if is3d and not co.get("anchor"):
                p.append(f"scene {i}: callouts in 3D scenes need an 'anchor' name returned by build()")
        svg = sc.get("svg")
        if svg:
            p += [f"scene {i}: {m}" for m in svg_problems(svg)]
        anims = sc.get("anims") or []
        if anims:
            base = svg
            ref = sc.get("same_as")
            while base is None and isinstance(ref, int) and 0 <= ref < len(scenes):
                base, ref = scenes[ref].get("svg"), scenes[ref].get("same_as")
            top_ids = top_level_ids(base or "")
            seen = set()
            for a in anims:
                aid = a.get("id")
                if aid in seen:
                    p.append(f"scene {i}: anim id '{aid}' used twice; put all its motion in one entry")
                seen.add(aid)
                if aid not in top_ids:
                    p.append(f"scene {i}: anim id '{aid}' must be a top-level <g id=...> in the drawing")
                bad = set(a) - ANIM_KEYS
                if bad:
                    p.append(f"scene {i}: unknown anim keys {sorted(bad)}")
        for co in sc.get("callouts") or []:
            if not co.get("anchor") and (not isinstance(co.get("x"), (int, float)) or not isinstance(co.get("y"), (int, float))):
                p.append(f"scene {i}: every callout needs numeric x and y (or an anchor in 3D scenes)")
            if len(co.get("title", "")) > 18 or len(co.get("text", "")) > 40:
                p.append(f"scene {i}: callout title max 18 and text max 40 characters")
    pron = script.get("pronounce", {})
    if not isinstance(pron, dict) or not all(isinstance(k, str) and isinstance(x, str) and k.strip() and x.strip()
                                             for k, x in pron.items()):
        p.append('"pronounce" must be a list of words like {"Chandrayaan": "Chun-druh-yaan"}')
    if script.get("send_prompt"):
        p.append("remove send_prompt: asking viewers to send or share is engagement bait")
    texts = [("caption", script.get("caption", ""))] + [
        (f"scene {i}", " ".join(str(sc.get(k, "")) for k in ("say", "say_roman", "show")))
        for i, sc in enumerate(scenes, 1)]
    for where, txt in texts:
        hit = BAIT.search(txt)
        if hit:
            p.append(f"{where}: no engagement requests ('{hit.group(0)}'); Instagram won't recommend "
                     "videos that ask for shares, comments, likes, tags, saves or follows")
    cap = script.get("caption", "")
    if not cap or len(cap) > 1900:
        p.append("caption must be 1-1900 characters")
    tags = script.get("hashtags", [])
    if not 1 <= len(tags) <= 5 or not all(re.fullmatch(r"#\w+", t) for t in tags):
        p.append("1-5 hashtags, each like #word")
    src = script.get("sources", [])
    if not src or not all(str(s).startswith("http") for s in src):
        p.append("at least one source URL is required")
    # Platform Guidelines + Legal & Claims Agents (pipeline/compliance.py): block, don't just warn
    import compliance
    recent = []
    if path is not None and Path(path).resolve().parent == QUEUE.resolve():   # real posts only, not test files
        recent = [r.get("caption") for r in posted_records()[-60:] if r.get("id") != script.get("id")]
    p += compliance.problems(script, recent)
    return p


def main(files):
    files = files or sorted(str(f) for f in QUEUE.glob("*.json"))
    bad = 0
    variety = {str(Path(k).resolve()): v for k, v in variety_problems().items()}
    for f in files:
        try:
            sc = read_json(f)
            issues = problems(sc, f) + variety.get(str(Path(f).resolve()), [])
            import hooks
            issues += hooks.problems(sc)
        except Exception as e:  # noqa: BLE001
            issues = [f"not valid JSON: {e}"]
        if issues:
            bad += 1
            print(f"FAIL {f}")
            for i in issues:
                print(f"  - {i}")
        else:
            print(f"ok   {f}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
