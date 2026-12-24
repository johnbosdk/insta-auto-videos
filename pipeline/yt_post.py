"""Post one approved reel to YouTube as a public Short through Buffer. Usage: yt_post.py VIDEO SCRIPT.json"""
import pathlib
import base64
import json
import os
import sys
import time
import requests

AUTH = {}
WIDE = json.loads((pathlib.Path(__file__).resolve().parent.parent / "config.json").read_text()).get("wide_hashtags", [])
# The science channel, by name. Buffer also holds the kids' channel, which must never get these reels.
CHANNEL_NAMES = {"abhishek jaiswal", "its ai abhishek"}


def pick(chans):
    hits = [c["id"] for c in chans
            if c["service"] == "youtube" and (c.get("displayName") or "").strip().lower() in CHANNEL_NAMES]
    if len(hits) != 1:
        raise SystemExit(f"not posted: expected one science channel on Buffer, found {len(hits)}")
    return hits[0]


def ask(q, v=None):
    r = requests.post("https://api.buffer.com", json={"query": q, "variables": v or {}}, headers=AUTH, timeout=90)
    body = r.json() if "json" in r.headers.get("content-type", "") else {}
    if not r.ok or body.get("errors"):
        raise SystemExit(f"buffer refused ({r.status_code}): {str(body.get('errors'))[:400]}")
    return body["data"]


def upload(video, script):
    AUTH["Authorization"] = f"Bearer {os.environ['BUFFER_API_KEY'].strip()}"
    org = ask("query { account { organizations { id } } }")["account"]["organizations"][0]["id"]
    chans = ask('query { channels(input: {organizationId: "%s"}) { id service displayName } }' % org)["channels"]
    channel = pick(chans)

    data = open(video, "rb").read()
    b64 = lambda s: base64.b64encode(s.encode()).decode()
    up = requests.post("https://uploads.buffer.com/uploads", data=data, timeout=600, headers={
        **AUTH, "Tus-Resumable": "1.0.0", "Content-Type": "application/offset+octet-stream",
        "Upload-Length": str(len(data)), "Upload-Metadata": f"filename {b64('short.mp4')},organizationId {b64(org)}"})
    print("upload:", up.status_code, up.text[:400])
    up.raise_for_status()
    asset = up.json()["id"]

    text = script["caption"] + "\n\n" + " ".join(list(dict.fromkeys(script["hashtags"] + WIDE))[:14] + ["#Shorts"])
    q = """mutation($input: CreatePostInput!) { createPost(input: $input) {
      ... on PostActionSuccess { post { id status } } ... on MutationError { message } } }"""
    inp = {"channelId": channel, "text": text, "schedulingType": "automatic", "mode": "shareNow",
           "assets": [{"video": {"id": asset}}],
           "metadata": {"youtube": {"title": script["title"][:100], "categoryId": "27", "privacy": "public",
                                    "type": "short", "madeForKids": False, "isAiGenerated": True}}}
    for n in range(10):
        res = ask(q, {"input": inp})["createPost"]
        if "post" in res:
            break
        print("buffer said:", res.get("message", "")[:400])
        if "ready" not in res.get("message", "").lower() and "process" not in res.get("message", "").lower():
            raise SystemExit("not posted: " + res.get("message", "")[:400])
        time.sleep(20)
    else:
        raise SystemExit("not posted after 10 tries: " + res.get("message", "")[:400])
    pid = res["post"]["id"]
    print("created", pid)
    for n in range(40):
        time.sleep(15)
        p = ask('query { post(input: {id: "%s"}) { status externalLink error { message } } }' % pid)["post"]
        print("status:", p["status"], p.get("externalLink"), (p.get("error") or {}).get("message"))
        if p["status"] in ("sent", "error"):
            break
    if p["status"] == "error":
        raise SystemExit("YouTube refused it: " + str((p.get("error") or {}).get("message"))[:300])
    return p.get("externalLink") or f"buffer post {pid} ({p['status']})"


if __name__ == "__main__":
    print(upload(sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))))
