"""Free, properly licensed photos from Wikimedia Commons.

A scene can name an exact file ("image": "File:Example.jpg") or give
search words ("image_query": "airplane window cabin"). Each photo used is
credited in the Instagram caption (author + licence), as the licences require.
"""
import hashlib
import html
import re
from pathlib import Path

import cv2
import numpy as np
import requests

API = "https://commons.wikimedia.org/w/api.php"
UA = "insta-auto-videos/1.0 (https://github.com/johnbosdk/insta-auto-videos; automated explainer videos)"
OK_MIME = {"image/jpeg", "image/png", "image/webp"}
OK_LICENCE = re.compile(r"^(cc0|public domain|pd|cc by|cc-by|cc by-sa|cc-by-sa|attribution)", re.I)


def _clean(s):
    s = re.sub(r"<[^>]+>", "", html.unescape(s or "")).strip()
    return re.sub(r"\s+", " ", s)[:80]


def _candidates(title=None, query=None):
    params = {"action": "query", "format": "json", "prop": "imageinfo",
              "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1600}
    if title:
        params["titles"] = title if title.startswith("File:") else f"File:{title}"
    else:
        params.update({"generator": "search", "gsrsearch": f"{query} filetype:bitmap",
                       "gsrnamespace": 6, "gsrlimit": 15})
    r = requests.get(API, params=params, headers={"User-Agent": UA}, timeout=30)
    r.raise_for_status()
    pages = list(r.json().get("query", {}).get("pages", {}).values())
    pages.sort(key=lambda p: p.get("index", 0))
    return pages


def fetch(title=None, query=None, cache=Path("out/images"), min_w=900, min_h=700):
    """Return (BGR image, credit dict) or (None, None)."""
    cache.mkdir(parents=True, exist_ok=True)
    tries = []
    if title:
        tries.append({"title": title})
    if query:
        tries.append({"query": query})
    for t in tries:
        try:
            pages = _candidates(**t)
        except Exception as e:  # noqa: BLE001
            print(f"image search failed for {t}: {e}")
            continue
        for p in pages:
            ii = (p.get("imageinfo") or [{}])[0]
            if ii.get("mime") not in OK_MIME:
                continue
            if ii.get("width", 0) < min_w or ii.get("height", 0) < min_h:
                continue
            meta = ii.get("extmetadata", {})
            lic = _clean(meta.get("LicenseShortName", {}).get("value", ""))
            if not OK_LICENCE.match(lic):
                continue
            url = ii.get("thumburl") or ii.get("url")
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
            if img is None:
                continue
            artist = _clean(meta.get("Artist", {}).get("value", "")) or "unknown author"
            return img, {"file": p.get("title"), "artist": artist, "license": lic,
                         "page": ii.get("descriptionurl")}
    return None, None
