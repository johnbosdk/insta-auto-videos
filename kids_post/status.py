"""Read only: how did a Buffer post go? status.py POST_ID"""
import os, re, sys
sys.path.insert(0, "pipeline")
import yt_post as yt
yt.AUTH["Authorization"] = f"Bearer {os.environ['BUFFER_API_KEY'].strip()}"
pid = sys.argv[1]
assert re.fullmatch(r"[0-9a-f]{24}", pid), "not a Buffer post id"
for f in ("status dueAt sentAt externalLink error { message }", "channel { displayName service }",
          "metadata { ... on YoutubePostMetadata { title privacy madeForKids isAiGenerated } }"):
    try:
        print("POST", yt.ask('query { post(input: {id: "%s"}) { %s } }' % (pid, f))["post"])
    except SystemExit as e:
        print("POST not readable:", str(e)[:250])
