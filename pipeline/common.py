"""Shared paths and helpers. Standard library only, so the hourly
"is anything due?" check runs without installing anything."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "queue"
POSTED = ROOT / "posted"
FAILED = ROOT / "failed"
STATE = ROOT / "state"
STATS = ROOT / "stats"
OUT = ROOT / "out"


def load_config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def local_tz(cfg=None):
    cfg = cfg or load_config()
    return timezone(timedelta(minutes=cfg.get("timezone_offset_minutes", 330)))


def parse_time(s):
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError(f"post_at needs a timezone: {s}")
    return dt


def now_utc():
    return datetime.now(timezone.utc)


def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write_json(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def posted_records():
    return sorted((read_json(p) for p in POSTED.glob("*.json")), key=lambda r: r.get("posted_at", ""))


def turn_count():
    """How many videos have gone out, counting ones later removed, so voices and wordings keep taking turns."""
    return len(list(POSTED.glob("*.json"))) + len(list((POSTED.parent / "removed").glob("*.json")))
