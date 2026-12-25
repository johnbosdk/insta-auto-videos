"""Take back ONE post that is still waiting in Buffer (never one that is already on YouTube). cancel.py FILE.json with {"post": id, "title": exact title}"""
import json, os, re, sys
sys.path.insert(0, "pipeline")
import yt_post as yt
yt.AUTH["Authorization"] = f"Bearer {os.environ['BUFFER_API_KEY'].strip()}"
d = json.load(open(sys.argv[1], encoding="utf-8")); pid = d["post"]
assert re.fullmatch(r"[0-9a-f]{24}", pid), "not a Buffer post id"
p = yt.ask('query { post(input: {id: "%s"}) { status dueAt sentAt channel { displayName } metadata { ... on YoutubePostMetadata { title } } } }' % pid)["post"]
print("POST", p)
if p["status"] != "scheduled" or p["sentAt"] or p["channel"]["displayName"].strip().lower() != "nanhe munne bacche" or p["metadata"]["title"] != d["title"]:
    raise SystemExit("not taken back: this is not that waiting post")
print("RESULT", yt.ask('mutation { deletePost(input: {id: "%s"}) { __typename } }' % pid))
try:
    print("NOW", yt.ask('query { post(input: {id: "%s"}) { status } }' % pid))
except SystemExit as e:
    print("NOW gone:", str(e)[:200])
