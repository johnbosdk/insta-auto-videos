"""Post one approved kids' Short to Nanhe Munne Bacche only, Made for Kids. Usage: post.py VIDEO SCRIPT.json"""
import hashlib, json, os, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, "pipeline")
import yt_post as yt

yt.CHANNEL_NAMES = {"nanhe munne bacche"}
_ask = yt.ask
AT = None   # set from "at" in the details file, e.g. "2026-12-24T18:00:00+05:30": Buffer posts it then


def ask(q, v=None):
    if v and "input" in v:
        y = v["input"]["metadata"]["youtube"]
        y["madeForKids"] = True
        print("sending:", {k: y[k] for k in ("title", "privacy", "type", "madeForKids", "isAiGenerated")})
        if AT:
            v["input"].update(mode="customScheduled", dueAt=AT.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"))
    res = _ask(q, v)
    if AT and v and "input" in v and "post" in res["createPost"]:
        pid = res["createPost"]["post"]["id"]
        p = _ask('query { post(input: {id: "%s"}) { id status dueAt } }' % pid)["post"]
        print("SCHEDULED", p)
        raise SystemExit(0 if p["status"] == "scheduled" else "check Buffer: it is not marked as scheduled")
    return res


yt.ask = ask
if __name__ == "__main__":
    video, script = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))
    if os.environ.get("GITHUB_RUN_ATTEMPT", "1") != "1":
        raise SystemExit("not posted: a re-run could post twice")
    if hashlib.sha256(open(video, "rb").read()).hexdigest() != script["sha256"]:
        raise SystemExit("not posted: this is not the approved video")
    if script.get("at"):
        AT = datetime.fromisoformat(script["at"])
        if not timedelta(minutes=10) < AT - datetime.now(timezone.utc) < timedelta(hours=48):
            raise SystemExit("not posted: the time must be 10 minutes to 48 hours from now")
    print("LINK", yt.upload(video, script))
