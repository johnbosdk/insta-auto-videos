"""Post one approved kids' Short to Nanhe Munne Bacche only, Made for Kids. Usage: post.py VIDEO SCRIPT.json"""
import hashlib, json, os, sys
sys.path.insert(0, "pipeline")
import yt_post as yt

yt.CHANNEL_NAMES = {"nanhe munne bacche"}
_ask = yt.ask


def ask(q, v=None):
    if v and "input" in v:
        y = v["input"]["metadata"]["youtube"]
        y["madeForKids"] = True
        print("sending:", {k: y[k] for k in ("title", "privacy", "type", "madeForKids", "isAiGenerated")})
    return _ask(q, v)


yt.ask = ask
if __name__ == "__main__":
    video, script = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))
    if os.environ.get("GITHUB_RUN_ATTEMPT", "1") != "1":
        raise SystemExit("not posted: a re-run could post twice")
    if hashlib.sha256(open(video, "rb").read()).hexdigest() != script["sha256"]:
        raise SystemExit("not posted: this is not the approved video")
    print("LINK", yt.upload(video, script))
