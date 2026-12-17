#!/usr/bin/env python3
"""Real video clips for scenes, from free and clearly safe sources only.

A scene asks for footage with search words ("video_query": "storm clouds timelapse") or names an
exact clip ("video": "pixabay:123456", "video": "File:Example.webm" or "video": "nasa:ID").
Sources, best first:

- Pixabay (only when the PIXABAY_API_KEY secret is set): Pixabay Content License, free for
  commercial use. Search answers are cached for 24 hours, as Pixabay's API rules ask.
- Wikimedia Commons: the same rules as photos (CC0, public domain or plain CC BY, on Commons for
  30+ days, no extra restrictions, no logo/poster/film-still style names).
- NASA's Image and Video Library, for space topics only: NASA media are not copyrighted, but items
  that credit someone else ("courtesy of", "copyright", "©") and talks or briefings are skipped.

Every clip is muted (the video has its own voice and music), trimmed to the scene and credited
like photos: a line in the caption and a row on the credits page.

    python3 pipeline/footage.py "storm clouds timelapse" [seconds]   # test a search, writes a still
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import images  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "out" / "footage"
SEARCH_CACHE = ROOT / "state" / "footage-search-cache.json"   # kept between runs (Pixabay asks for 24 h)
UA = images.UA
MAX_BYTES = 180 * 1024 * 1024
VIDEO_MIME = {"video/webm", "video/ogg", "application/ogg", "video/mp4"}
NASA_SKIP = re.compile(r"\b(courtesy|copyright|©|briefing|press conference|news conference|interview|webinar|"
                       r"lecture|panel|q&a|hangout|town hall|podcast|live coverage|launch coverage|"
                       r"livestream|ceremony|speech|remarks|award|what'?s up|tips|episode|news|update|"
                       r"show|vlog|tutorial|explained|presentation|talk)\b", re.I)   # narrated shows: faces, own text


STOP = {"the", "and", "with", "for", "from", "into", "over", "under", "close", "view", "shot", "slow", "motion",
        "timelapse", "time", "lapse", "night", "day", "background", "footage", "video", "clip", "aerial"}
PEOPLE = re.compile(r"\b(man|men|woman|women|girl|boy|people|person|portrait|model|face|child|kid|baby|"
                    r"couple|lady|guy|businessman|selfie)\b")


# ------------------------------------------------------------------ small helpers
def _get(url, params=None, timeout=40):
    for attempt in range(3):
        r = requests.get(url, params=params, headers={"User-Agent": UA}, timeout=timeout)
        if r.status_code == 429:
            time.sleep(5 * (attempt + 1))
            continue
        r.raise_for_status()
        return r
    r.raise_for_status()


def _cached_search(key, fetch):
    """Search answers are kept for 24 hours (Pixabay's rule; harmless for the others)."""
    try:
        cache = json.loads(SEARCH_CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    now = time.time()
    cache = {k: v for k, v in cache.items() if now - v.get("t", 0) < 86400}
    if key in cache:
        return [h for h in cache[key]["hits"] if _still_ok(h)]   # today's rules apply to cached answers too
    hits = fetch()
    cache[key] = {"t": now, "hits": hits}
    try:
        SEARCH_CACHE.parent.mkdir(exist_ok=True)
        SEARCH_CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return hits


def _still_ok(h):
    """Re-check a cached hit against the current filters (they may be stricter than when it was cached)."""
    name = (h.get("credit") or {}).get("file", "") + " " + h.get("tags", "")
    if images.RISKY_NAME.search(name):
        return False
    return h.get("source") == "Pixabay" or not NASA_SKIP.search(name)


def fit_mode(w, h, bw, bh):
    """'full' when the clip can fill the vertical screen without visible upscaling, else 'framed'."""
    if not w or not h:
        return "framed"
    return "full" if max(bw / w, bh / h) <= 2.2 else "framed"   # HD fills the screen: framed cards looked cheap


# ------------------------------------------------------------------ sources
def pixabay(query, per_page=20):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return []

    def fetch():
        d = _get("https://pixabay.com/api/videos/", {"key": key, "q": query[:100], "safesearch": "true",
                                                       "per_page": per_page, "order": "popular"}).json()
        out = []
        keys = {w for w in re.findall(r"[a-z]{3,}", query.lower()) if w not in STOP}
        for h in d.get("hits", []):
            tags = h.get("tags", "").lower()
            if images.RISKY_NAME.search(tags) or PEOPLE.search(tags):
                continue
            if keys and not any(k in tags for k in keys):        # its tags must share a key word with the scene
                continue
            rend = {k: v for k, v in (h.get("videos") or {}).items() if v.get("url")}
            out.append({"source": "Pixabay", "id": f"pixabay:{h['id']}", "duration": h.get("duration", 0),
                        "renditions": rend, "tags": h.get("tags", ""),
                        "credit": {"file": f"Pixabay video {h['id']} ({h.get('tags', '')[:50]})",
                                   "artist": h.get("user") or "Pixabay contributor",
                                   "license": "Pixabay Content License",
                                   "license_url": "https://pixabay.com/service/license-summary/",
                                   "page": h.get("pageURL"), "source": "Pixabay", "kind": "video"}})
        return out
    return _cached_search(f"v3|pixabay|{query.lower()}", fetch)


def _commons_ok(page):
    ii = (page.get("imageinfo") or [{}])[0]
    meta = ii.get("extmetadata", {})
    title = page.get("title", "")
    lic = images._clean(meta.get("LicenseShortName", {}).get("value", ""))
    if ii.get("mime") not in VIDEO_MIME:
        return None
    if ii.get("width", 0) < 640 or ii.get("height", 0) < 360 or ii.get("size", 0) > MAX_BYTES:
        return None
    if float(ii.get("duration") or 0) < 3:
        return None
    if not images.licence_ok(lic) or images._clean(meta.get("Restrictions", {}).get("value", "")):
        return None
    if images.RISKY_NAME.search(title) or NASA_SKIP.search(title):
        return None
    try:
        up = datetime.fromisoformat(ii["timestamp"].replace("Z", "+00:00"))
        if datetime.now(timezone.utc) - up < images.MIN_AGE:
            return None
    except (KeyError, ValueError):
        return None
    w, h = ii.get("width"), ii.get("height")
    return {"source": "Wikimedia Commons", "id": title, "duration": float(ii.get("duration") or 0),
            "renditions": {"original": {"url": ii.get("url"), "width": w, "height": h, "size": ii.get("size", 0)}},
            "credit": {"file": title,
                       "artist": images._clean(meta.get("Artist", {}).get("value", ""))
                       or images._clean(meta.get("Credit", {}).get("value", "")) or "Unknown author",
                       "license": lic, "license_url": images._clean(meta.get("LicenseUrl", {}).get("value", ""), 200),
                       "page": ii.get("descriptionurl"), "source": "Wikimedia Commons", "kind": "video"}}


def commons(query=None, title=None):
    params = {"action": "query", "format": "json", "prop": "imageinfo",
              "iiprop": "url|size|mime|extmetadata|timestamp"}
    if title:
        params["titles"] = title if title.startswith("File:") else f"File:{title}"
    else:
        params.update({"generator": "search", "gsrsearch": f"{query} filetype:video", "gsrnamespace": 6,
                       "gsrlimit": 25})

    def fetch():
        pages = list(_get(images.API, params).json().get("query", {}).get("pages", {}).values())
        pages.sort(key=lambda p: p.get("index", 0))
        return [c for c in (_commons_ok(p) for p in pages) if c]
    return _cached_search(f"v2|commons|{title or query.lower()}", fetch)


def nasa(query=None, nasa_id=None):
    def fetch():
        if nasa_id:
            items = _get("https://images-api.nasa.gov/search", {"nasa_id": nasa_id}).json()["collection"]["items"]
        else:
            items = _get("https://images-api.nasa.gov/search",
                         {"q": query, "media_type": "video", "page_size": 25}).json()["collection"]["items"]
        out = []
        for it in items:
            d = (it.get("data") or [{}])[0]
            text = " ".join(str(d.get(k, "")) for k in ("title", "description", "secondary_creator", "photographer"))
            if d.get("media_type") != "video" or NASA_SKIP.search(text) or images.RISKY_NAME.search(d.get("title", "")):
                continue
            nid = d.get("nasa_id")
            out.append({"source": "NASA", "id": f"nasa:{nid}", "duration": 0, "collection": it.get("href"),
                        "credit": {"file": f"NASA video {nid} ({d.get('title', '')[:50]})",
                                   "artist": d.get("center") and f"NASA {d['center']}" or "NASA",
                                   "license": "Public domain (NASA media guidelines)",
                                   "license_url": "https://www.nasa.gov/nasa-brand-center/images-and-media/",
                                   "page": f"https://images.nasa.gov/details/{nid}", "source": "NASA", "kind": "video"}})
        return out
    return _cached_search(f"v2|nasa|{nasa_id or query.lower()}", fetch)


def _nasa_renditions(c):
    files = _get(c["collection"]).json()
    rend = {}
    for name in ("large", "medium", "small", "mobile"):
        u = next((f for f in files if f.endswith(f"~{name}.mp4")), None)
        if u:
            rend[name] = {"url": u.replace("http://", "https://"), "width": 0, "height": 0, "size": 0}
    return rend


# ------------------------------------------------------------------ choosing and preparing a clip
def candidates(query=None, exact=None, category=None):
    if exact:
        if exact.startswith("pixabay:"):
            hits = [h for h in pixabay(exact.split(":", 1)[1]) if h["id"] == exact] or \
                   [h for h in (pixabay(query) if query else []) if h["id"] == exact]
            return hits
        if exact.startswith("nasa:"):
            return nasa(nasa_id=exact.split(":", 1)[1])
        return commons(title=exact)
    out = []
    for src in (lambda: pixabay(query), lambda: commons(query),
                lambda: nasa(query) if category == "space" else []):
        try:
            out += src()
        except Exception as e:  # noqa: BLE001
            print(f"footage search failed ({query}): {e}")
    return out


def _probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", str(path)],
                       capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    st = (d.get("streams") or [{}])[0]
    return st.get("width", 0), st.get("height", 0), float((d.get("format") or {}).get("duration") or 0)


def _download(url):
    CACHE.mkdir(parents=True, exist_ok=True)
    ext = Path(url.split("?")[0]).suffix or ".mp4"
    f = CACHE / (hashlib.sha1(url.encode()).hexdigest()[:16] + ext)
    if f.exists() and f.stat().st_size > 0:
        return f
    with requests.get(url, headers={"User-Agent": UA}, timeout=120, stream=True) as r:
        r.raise_for_status()
        n = 0
        tmp = f.with_suffix(".part")
        with open(tmp, "wb") as out:
            for chunk in r.iter_content(1 << 20):
                n += len(chunk)
                if n > MAX_BYTES:
                    raise RuntimeError("clip too large")
                out.write(chunk)
    tmp.rename(f)
    return f


def _pick_rendition(c, bw, bh):
    rend = c.get("renditions") or (_nasa_renditions(c) if c["source"] == "NASA" else {})
    usable = [(k, v) for k, v in rend.items() if v.get("url") and (v.get("size") or 0) <= MAX_BYTES]
    if not usable:
        return None, None
    full = [(k, v) for k, v in usable if v.get("width") and fit_mode(v["width"], v["height"], bw, bh) == "full"]
    if full:   # smallest file that can still fill the screen
        return min(full, key=lambda kv: kv[1].get("size") or 1e12)[1], "full"
    # framed card is at most 980 px wide: the smallest rendition at least 1200 px wide is plenty
    wide = [(k, v) for k, v in usable if (v.get("width") or 0) >= 1200]
    pick = min(wide, key=lambda kv: kv[1]["width"])[1] if wide else \
        max(usable, key=lambda kv: kv[1].get("width") or 0)[1]
    return pick, None


def prepare(c, dur, out_dir, bw, bh, card_wh):
    """Download one candidate and cut it to `dur` seconds at 30 fps, muted.

    Returns {"path", "mode" ('full'|'framed'), "credit"} or None. 'full' clips are bw x bh (+1 row
    so the height is even); 'framed' clips are card_wh."""
    rend, mode = _pick_rendition(c, bw, bh)
    if not rend:
        return None
    src = _download(rend["url"])
    w, h, length = _probe(src)
    if not w or not h or length < 2:
        return None
    mode = mode or fit_mode(w, h, bw, bh)
    start = min(max(0.0, length * 0.12), max(0.0, length - dur - 0.2)) if length > dur + 0.5 else 0.0
    loop = length < dur + 0.3
    if mode == "full":
        ow, oh = bw + bw % 2, bh + bh % 2
    else:
        cw, ch = card_wh(w, h)
        ow, oh = cw - cw % 2, ch - ch % 2
    out = Path(out_dir) / f"clip-{hashlib.sha1((rend['url'] + f'{dur:.2f}').encode()).hexdigest()[:12]}.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y"] + (["-stream_loop", "-1"] if loop else []) + \
          ["-ss", f"{start:.2f}", "-i", str(src), "-t", f"{dur:.2f}", "-an",
           "-vf", f"scale={ow}:{oh}:force_original_aspect_ratio=increase,crop={ow}:{oh},fps=30,setsar=1",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", str(out)]
    if subprocess.run(cmd).returncode != 0 or not out.exists():
        return None
    return {"path": out, "mode": mode, "credit": c["credit"], "id": c["id"], "looped": loop}


def find(query=None, exact=None, dur=5.0, out_dir=None, bw=1274, bh=2265, card_wh=None, category=None, used=()):
    """The first usable clip for a scene, or None."""
    card_wh = card_wh or (lambda w, h: (min(980, int(540 * w / h)), min(540, int(980 * h / w))))
    out_dir = Path(out_dir or CACHE)
    out_dir.mkdir(parents=True, exist_ok=True)
    for c in candidates(query, exact, category)[:8]:
        if c["id"] in used:
            continue
        if c.get("duration") and c["duration"] < min(dur, 4):
            continue
        try:
            got = prepare(c, dur, out_dir, bw, bh, card_wh)
        except Exception as e:  # noqa: BLE001
            print(f"clip {c['id']} not usable: {e}")
            continue
        if got:
            return got
    return None


class Clip:
    """Reads a prepared clip frame by frame (scene time in seconds -> BGR frame); holds the last frame."""

    def __init__(self, path, rows=None):
        import cv2
        self.cap = cv2.VideoCapture(str(path))
        self.n, self.last, self.rows = 0, None, rows

    def frame(self, ts, fps=30):
        want = int(ts * fps)
        while self.n <= want:
            ok, f = self.cap.read()
            if not ok:
                break
            self.last = f[:self.rows] if self.rows else f
            self.n += 1
        return self.last


if __name__ == "__main__":
    q = sys.argv[1] if len(sys.argv) > 1 else "storm clouds timelapse"
    d = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
    cands = candidates(q, category="space")
    print(f"{len(cands)} usable clips for '{q}' "
          f"({'with' if os.environ.get('PIXABAY_API_KEY') else 'without'} Pixabay):")
    for c in cands[:10]:
        print(f"  {c['source']:18s} {c['id'][:70]:70s} {c.get('duration') or '?'} s")
    got = find(q, dur=d, out_dir=ROOT / "out" / "footage-test")
    if got:
        import cv2
        cl = Clip(got["path"])
        f = cl.frame(d / 2)
        still = ROOT / "out" / "footage-test" / (re.sub(r"\W+", "-", q)[:40] + ".jpg")
        cv2.imwrite(str(still), f)
        print(f"picked {got['id']} ({got['mode']}{', looped' if got['looped'] else ''}), still: {still}")
    else:
        print("no clip could be prepared")
