"""Upload a checked long video to YouTube through Zernio, then confirm what happened. Prints no keys.

    python pipeline/long_upload.py long/<id>.json <folder with mp4, jpg, listen-back.json>
"""
import json
import os
import sys
import time
from pathlib import Path

import requests

API = "https://zernio.com/api/v1"
CHANNEL_NAMES = {"abhishek jaiswal", "its ai abhishek", "it's ai abhishek"}


def main(script_path, folder):
    script = json.loads(Path(script_path).read_text(encoding="utf-8"))
    folder, sid = Path(folder), script["id"]
    report = json.loads((folder / "listen-back.json").read_text(encoding="utf-8"))
    if len(report) != len(script["scenes"]) or any(r["unclear_words"] for r in report):
        raise SystemExit("listen-back report is missing or not clean: not uploading")
    head = {"Authorization": f"Bearer {os.environ['ZERNIO_API_KEY'].strip()}"}

    def call(method, path, **kw):
        r = requests.request(method, API + path, headers=head, timeout=120, **kw)
        if not r.ok:
            raise SystemExit(f"zernio {method} {path}: {r.status_code} {r.text[:600]}")
        return r.json()

    # The science channel, by name: Zernio may also hold the kids' channel, which must never get these videos.
    acc = [a for a in call("GET", "/accounts").get("accounts", []) if a.get("platform") == "youtube"
           and (a.get("displayName") or a.get("username") or "").strip().lower() in CHANNEL_NAMES]
    if len(acc) != 1:
        raise SystemExit(f"not uploading: expected one science channel on Zernio, found {len(acc)}")
    urls = {}
    for kind, f, mime in (("video", folder / f"{sid}.mp4", "video/mp4"), ("thumb", folder / f"{sid}.jpg", "image/jpeg")):
        p = call("POST", "/media/presign", json={"filename": f.name, "contentType": mime, "size": f.stat().st_size})
        with open(f, "rb") as fh:
            requests.put(p["uploadUrl"], data=fh, headers={"Content-Type": mime}, timeout=900).raise_for_status()
        urls[kind] = p["publicUrl"]
    credits = json.loads((folder / "info.json").read_text(encoding="utf-8")).get("credits") or []
    description = script["description"] + ("\n\nFootage:\n" + "\n".join(credits) if credits else "")
    body = {"content": description[:4900], "tags": script["tags"], "publishNow": True,
            "mediaItems": [{"type": "video", "url": urls["video"], "thumbnail": urls["thumb"]}],
            "platforms": [{"platform": "youtube", "accountId": acc[0]["_id"], "platformSpecificData": {
                "title": script["title"], "visibility": "public", "categoryId": "28", "madeForKids": False,
                "containsSyntheticMedia": True}}]}
    post = call("POST", "/posts", json=body).get("post", {})
    pid = post.get("_id")
    print("zernio post id:", pid)
    for _ in range(40):
        for p in post.get("platforms", []):
            print("status:", p.get("status"), p.get("platformPostUrl") or "", str(p.get("errorMessage") or "")[:300])
            if p.get("status") == "published" and p.get("platformPostUrl"):
                return
            if p.get("status") == "failed":
                raise SystemExit("YouTube upload failed")
        time.sleep(30)
        post = call("GET", f"/posts/{pid}").get("post", {})
    raise SystemExit("still not confirmed after 20 minutes: check before retrying")


if __name__ == "__main__":
    main(*sys.argv[1:3])
