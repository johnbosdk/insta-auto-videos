"""Photos from Wikimedia Commons, accepted only when they are clearly safe to use.

A scene can name an exact file ("image": "File:Example.jpg") or give search
words ("image_query": "airplane window cabin"). A photo is used only if ALL of
these hold:

- licence is CC0, public domain or plain CC BY (no share-alike, no GFDL,
  nothing "non-commercial" or "no derivatives"),
- the file page lists no extra restrictions (trademark, personality rights...),
- it has been on Commons for at least 30 days (copyright violations
  uploaded by mistake are normally deleted well within that time),
- the file name doesn't suggest a logo, poster, screenshot, cover art,
  film still, cartoon or similar,
- it's a real photo (JPEG/PNG/WebP) of decent size.

Every photo used is credited: a short line in the Instagram caption plus a
full credits page (title, author, source, licence link, changes made).
"""
import hashlib
import html
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import cv2
import numpy as np
import requests

API = "https://commons.wikimedia.org/w/api.php"
UA = "insta-auto-videos/1.0 (https://github.com/johnbosdk/insta-auto-videos; automated explainer videos)"
OK_MIME = {"image/jpeg", "image/png", "image/webp"}
MIN_AGE = timedelta(days=30)
RISKY_NAME = re.compile(
    r"\b(logos?|posters?|screenshots?|screen[ _-]?shots?|screen[ _-]?caps?|albums?|cover[ _-]?art|"
    r"book[ _-]?covers?|dvd|blu-?ray|film[ _-]?stills?|movie[ _-]?stills?|trailers?|comics?|manga|"
    r"anime|cartoons?|mascots?|memes?|wallpapers?|fan[ _-]?art|banners?|adverts?|advertisements?|"
    r"billboards?|packaging|stickers?|tattoos?|graffiti|murals?|sculptures?|statues?|paintings?|"
    r"artworks?|gameplay|video[ _-]?games?)\b",
    re.I)


def licence_ok(lic):
    """CC0, public domain or plain CC BY only."""
    l = (lic or "").strip().lower()
    if not l or re.search(r"\b(sa|nc|nd)\b|share|gfdl|fal\b|non-?commercial|no ?deriv", l):
        return False
    return bool(re.match(r"^(cc0(\s*1\.0)?|public domain|pd\b.*|cc[ -]by(?:[ -]\d(?:\.\d)?)?(?:\s+[a-z]{2,3})?)$", l))


def _clean(s, n=90):
    s = re.sub(r"<[^>]+>", "", html.unescape(s or "")).strip()
    return re.sub(r"\s+", " ", s)[:n]


def _candidates(title=None, query=None):
    params = {"action": "query", "format": "json", "prop": "imageinfo",
              "iiprop": "url|size|mime|extmetadata|timestamp", "iiurlwidth": 2000}
    if title:
        params["titles"] = title if title.startswith("File:") else f"File:{title}"
    else:
        params.update({"generator": "search", "gsrsearch": f"{query} filetype:bitmap",
                       "gsrnamespace": 6, "gsrlimit": 30})
    r = requests.get(API, params=params, headers={"User-Agent": UA}, timeout=30)
    r.raise_for_status()
    pages = list(r.json().get("query", {}).get("pages", {}).values())
    pages.sort(key=lambda p: p.get("index", 0))
    return pages


def check(page, min_w=900, min_h=700):
    """Return (ok, reason, info) for one Commons file page."""
    ii = (page.get("imageinfo") or [{}])[0]
    meta = ii.get("extmetadata", {})
    title = page.get("title", "")
    lic = _clean(meta.get("LicenseShortName", {}).get("value", ""))
    if ii.get("mime") not in OK_MIME:
        return False, "not a photo", None
    if ii.get("width", 0) < min_w or ii.get("height", 0) < min_h:
        return False, "too small", None
    if not licence_ok(lic):
        return False, f"licence not allowed: {lic or 'none'}", None
    if _clean(meta.get("Restrictions", {}).get("value", "")):
        return False, "has extra restrictions (trademark/personality rights)", None
    if RISKY_NAME.search(title):
        return False, "file name suggests artwork, logo, poster or similar", None
    try:
        up = datetime.fromisoformat(ii["timestamp"].replace("Z", "+00:00"))
        if datetime.now(timezone.utc) - up < MIN_AGE:
            return False, "uploaded less than 30 days ago", None
    except (KeyError, ValueError):
        return False, "unknown upload date", None
    info = {
        "file": title,
        "artist": _clean(meta.get("Artist", {}).get("value", "")) or _clean(meta.get("Credit", {}).get("value", "")) or "Unknown author",
        "license": lic,
        "license_url": _clean(meta.get("LicenseUrl", {}).get("value", ""), 200),
        "page": ii.get("descriptionurl"),
        "url": ii.get("thumburl") or ii.get("url"),
    }
    return True, "ok", info


def fetch(title=None, query=None, cache=Path("out/images")):
    """Return (BGR image, credit dict) or (None, None)."""
    cache.mkdir(parents=True, exist_ok=True)
    tries = ([{"title": title}] if title else []) + ([{"query": query}] if query else [])
    for t in tries:
        try:
            pages = _candidates(**t)
        except Exception as e:  # noqa: BLE001
            print(f"image search failed for {t}: {e}")
            continue
        for p in pages:
            ok, why, info = check(p)
            if not ok:
                if "title" in t:
                    print(f"skipped {p.get('title')}: {why}")
                continue
            url = info.pop("url")
            f = cache / (hashlib.sha1(url.encode()).hexdigest()[:16] + ".img")
            if not f.exists():
                try:
                    d = requests.get(url, headers={"User-Agent": UA}, timeout=60)
                    d.raise_for_status()
                    f.write_bytes(d.content)
                except Exception as e:  # noqa: BLE001
                    print(f"download failed {url}: {e}")
                    continue
            img = cv2.imdecode(np.frombuffer(f.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
            if img is not None:
                return img, info
    return None, None
