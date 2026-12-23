"""Read-only: which YouTube channel do the Zernio and Buffer keys see? Posts nothing, prints no keys."""
import os
import requests


def zernio():
    key = os.environ.get("ZERNIO_API_KEY", "").strip()
    if not key:
        return print("zernio: ZERNIO_API_KEY is not saved")
    r = requests.get("https://zernio.com/api/v1/accounts", headers={"Authorization": f"Bearer {key}"}, timeout=60)
    if not r.ok:
        return print(f"zernio: refused ({r.status_code})")
    for a in r.json().get("accounts", []):
        print("zernio:", a.get("platform"), "|", a.get("displayName") or a.get("username"), "| active:", a.get("isActive"))


def buffer():
    key = os.environ.get("BUFFER_API_KEY", "").strip()
    if not key:
        return print("buffer: BUFFER_API_KEY is not saved")

    def ask(q):
        r = requests.post("https://api.buffer.com", json={"query": q},
                          headers={"Authorization": f"Bearer {key}"}, timeout=60)
        if not r.ok or r.json().get("errors"):
            raise SystemExit(f"buffer: refused ({r.status_code}) {str(r.json().get('errors'))[:200]}")
        return r.json()["data"]

    for org in ask("query { account { organizations { id } } }")["account"]["organizations"]:
        q = 'query { channels(input: {organizationId: "%s"}) { service displayName isDisconnected } }' % org["id"]
        for c in ask(q)["channels"]:
            print("buffer:", c["service"], "|", c["displayName"], "| disconnected:", c["isDisconnected"])


for fn in (zernio, buffer):
    try:
        fn()
    except (Exception, SystemExit) as e:  # noqa: BLE001
        print(f"{fn.__name__}: {str(e)[:300]}")
