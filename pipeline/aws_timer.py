"""AWS timer (runs in AWS Lambda as insta-post-timer, created with CloudFormation stack "insta-post-timer").

EventBridge Scheduler (India time): post.yml every 15 min (:02 :17 :32 :47), competitors.yml 05:55,
insights.yml 06:10 and 22:10, backup-writer.yml 07:50 and 11:50 (dry_run false). It reads a fine-grained
GitHub key (Actions read/write on this repo only) from SSM Parameter Store /insta-auto-videos/github-token.
The GitHub timers in the workflows stay as a backup; extra runs do nothing when nothing is due.
"""
import json, os, urllib.request, urllib.error
import boto3

ssm = boto3.client("ssm")
REPO = os.environ["REPO"]
PARAM = os.environ["TOKEN_PARAM"]


def handler(event, context):
    """Start one GitHub Actions workflow (the free GitHub timer often skips runs)."""
    wf = event.get("workflow", "post.yml")
    inputs = event.get("inputs") or {}
    tok = ssm.get_parameter(Name=PARAM, WithDecryption=True)["Parameter"]["Value"].strip()
    if not tok or tok.startswith("PASTE"):
        print("GitHub key not set yet in Parameter Store")
        return {"ok": False, "reason": "token not set"}
    body = {"ref": "main"}
    if inputs:
        body["inputs"] = inputs
    req = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/actions/workflows/{wf}/dispatches",
        data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "insta-post-timer"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            status = r.status
    except urllib.error.HTTPError as e:
        status = e.code
        print(f"GitHub answered {status}: {e.read()[:300]!r}")
    print(f"{wf}: {status}")
    return {"ok": status == 204, "status": status}
