"""3D scenes: three.js rendered in headless Chrome, one exact frame at a time.

    with Stage() as st:
        st.load(code, params)           # the scene's build() code (see WRITER.md)
        img, anchors = st.frame(1.25)   # BGR image + {name: (x, y, visible)} screen points

Runs on a CPU (software WebGL), so it works on GitHub's free runners.
"""
import base64
import functools
import http.server
import os
import shutil
import threading
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
CHROME_ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist",
               "--enable-webgl", "--no-proxy-server", "--disable-dev-shm-usage"]


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def _chrome_path():
    for p in (os.environ.get("CHROME_PATH"), shutil.which("google-chrome"), shutil.which("chromium"),
              shutil.which("chromium-browser")):
        if p and Path(p).exists():
            return p
    return None


class Stage:
    def __init__(self, w=1080, h=1920):
        self.w, self.h = w, h

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        handler = functools.partial(_Quiet, directory=str(WEB))
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.pw = sync_playwright().start()
        kw = {"headless": True, "args": CHROME_ARGS}
        exe = _chrome_path()
        if exe:
            kw["executable_path"] = exe
        self.browser = self.pw.chromium.launch(**kw)
        self.page = self.browser.new_page(viewport={"width": self.w, "height": self.h})
        self.console = []
        self.page.on("console", lambda m: self.console.append(f"{m.type}: {m.text}"))
        self.page.on("pageerror", lambda e: self.console.append(f"pageerror: {e}"))
        port = self.httpd.server_address[1]
        self.page.goto(f"http://127.0.0.1:{port}/stage.html?w={self.w}&h={self.h}")
        self.page.wait_for_function("window.stage && window.stage.ready", timeout=60000)
        return self

    def __exit__(self, *exc):
        if getattr(self, "_closed", False):
            return
        self._closed = True
        try:
            self.browser.close()
            self.pw.stop()
        except Exception:  # noqa: BLE001
            pass
        finally:
            self.httpd.shutdown()

    def load(self, code, params=None):
        r = self.page.evaluate("([c, p]) => window.stage.load(c, p)", [code, params or {}])
        if not r.get("ok"):
            raise RuntimeError("3D scene failed to load:\n" + r.get("error", "?") + "\n" + "\n".join(self.console[-5:]))

    def frame(self, t, quality=0.92):
        r = self.page.evaluate("([t, q]) => window.stage.frame(t, q)", [float(t), quality])
        if "error" in r:
            raise RuntimeError("3D frame failed: " + r["error"])
        data = base64.b64decode(r["img"].split(",", 1)[1])
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img.shape[1] != 1080:
            img = cv2.resize(img, (1080, 1920), interpolation=cv2.INTER_CUBIC)
        return img, {k: tuple(v) for k, v in (r.get("anchors") or {}).items()}
