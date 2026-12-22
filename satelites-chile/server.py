"""Small web server for the Chilean satellite tracker.

Serves the page in ./web and an /api/tle endpoint that downloads fresh orbital
elements (TLE) from CelesTrak, caches them on disk and falls back to the last
good copy, or to the TLE bundled with the page, when CelesTrak can't be reached.
Standard library only.
"""

from __future__ import annotations

import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WEB = Path(__file__).parent / "web"
SAT_IDS = [s.strip() for s in os.environ.get("SAT_IDS", "69911,60532,38011,25395").split(",") if s.strip()]
TTL = float(os.environ.get("TLE_TTL_HOURS", "6")) * 3600
CACHE = Path(os.environ.get("TLE_CACHE", "/data/tle.txt"))
CELESTRAK = "https://celestrak.org/NORAD/elements/gp.php?FORMAT=TLE&CATNR={}"

_lock = threading.Lock()


def valid_tle(text: str) -> bool:
    """True when the text holds at least one line-1/line-2 pair."""
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    return any(a.startswith("1 ") and b.startswith("2 ") for a, b in zip(lines, lines[1:]))


def download(ids: list[str], timeout: float = 10) -> str:
    """Fetch the TLE of each NORAD id from CelesTrak (one request each, as its API asks)."""
    def one(sat_id: str) -> str:
        req = urllib.request.Request(CELESTRAK.format(sat_id), headers={"User-Agent": "satelites-chile/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")

    with ThreadPoolExecutor(max_workers=4) as pool:
        bodies = list(pool.map(one, ids))
    parts = [b.strip() for b in bodies if valid_tle(b)]
    if not parts:
        raise RuntimeError("CelesTrak returned no TLE")
    return "\n".join(parts) + "\n"


def get_tle(now: float | None = None, fetch=download) -> dict:
    """Return {"tle", "source", "updated"}: cached if fresh, else downloaded, else the best fallback."""
    now = time.time() if now is None else now
    with _lock:
        if CACHE.exists() and now - CACHE.stat().st_mtime < TTL:
            return {"tle": CACHE.read_text(), "source": "celestrak", "updated": CACHE.stat().st_mtime}
        try:
            text = fetch(SAT_IDS)
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(text)
            return {"tle": text, "source": "celestrak", "updated": now}
        except Exception:
            if CACHE.exists():
                return {"tle": CACHE.read_text(), "source": "cache", "updated": CACHE.stat().st_mtime}
            bundled = WEB / "tle.txt"
            return {"tle": bundled.read_text(), "source": "bundled", "updated": bundled.stat().st_mtime}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(WEB), **kw)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/healthz":
            return self._json({"ok": True})
        if path == "/api/tle":
            return self._json(get_tle())
        return super().do_GET()

    def _json(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        if "/healthz" not in (args[0] if args else ""):
            super().log_message(fmt, *args)


def main():
    port = int(os.environ.get("PORT", "8080"))
    print(f"Satélites chilenos en http://localhost:{port}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
