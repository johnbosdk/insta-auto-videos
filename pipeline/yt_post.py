"""Post one approved reel to YouTube as a public Short through Zernio. Usage: yt_post.py VIDEO SCRIPT.json"""
import pathlib
import json
import os
import sys
import time
import requests

API = "https://zernio.com/api/v1"
WIDE = json.loads((pathlib.Path(__file__).resolve().parent.parent / "config.json").read_text()).get("wide_hashtags", [])
# The science channel, by name. Zernio also holds the kids' channel, which must never get these reels.
CHANNEL_NAMES = {"abhishek jaiswal", "its ai abhishek", "it's ai abhishek"}


def upload(video, script):
    """30 Dec 2026: through Zernio (free for 2 accounts). Buffer's free plan stopped publishing to YouTube."""
    head = {"Authorization": f"Bearer {os.environ['ZERNIO_API_KEY'].strip()}"}

    def call(method, path, **kw):
        r = requests.request(method, API + path, headers=head, timeout=120, **kw)
        if not r.ok:
            raise SystemExit(f"zernio {method} {path}: {r.status_code} {r.text[:600]}")
        return r.json()

    acc = [a for a in call("GET", "/accounts").get("accounts", []) if a.get("platform") == "youtube"
           and (a.get("displayName") or a.get("username") or "").strip().lower() in CHANNEL_NAMES]
    if len(acc) != 1:
        raise SystemExit(f"not posted: expected one science channel on Zernio, found {len(acc)}")
    video = pathlib.Path(video)
    p = call("POST", "/media/presign", json={"filename": video.name, "contentType": "video/mp4",
                                             "size": video.stat().st_size})
    with open(video, "rb") as fh:
        requests.put(p["uploadUrl"], data=fh, headers={"Content-Type": "video/mp4"}, timeout=600).raise_for_status()
    tags = list(dict.fromkeys(script["hashtags"] + WIDE))[:14] + ["#Shorts"]
    body = {"content": script["caption"] + "\n\n" + " ".join(tags), "publishNow": True,
            "mediaItems": [{"type": "video", "url": p["publicUrl"]}],
            "platforms": [{"platform": "youtube", "accountId": acc[0]["_id"], "platformSpecificData": {
                "title": script["title"][:100], "visibility": "public", "categoryId": "27", "madeForKids": False,
                "containsSyntheticMedia": True}}]}
    post = call("POST", "/posts", json=body).get("post", {})
    pid = post.get("_id")
    print("zernio post id:", pid)
    for _ in range(40):
        for x in post.get("platforms", []):
            print("status:", x.get("status"), x.get("platformPostUrl") or "", str(x.get("errorMessage") or "")[:300])
            if x.get("status") == "published" and x.get("platformPostUrl"):
                return x["platformPostUrl"]
            if x.get("status") == "failed":
                raise SystemExit("YouTube upload failed")
        time.sleep(15)
        post = call("GET", f"/posts/{pid}").get("post", {})
    return f"zernio post {pid} (not yet confirmed)"


if __name__ == "__main__":
    print(upload(sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))))
