"""Vercel Function entrypoint: every request is routed here by vercel.json."""
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app  # noqa: E402

_ready = False
_lock = threading.Lock()


def _initialize_once():
    global _ready
    if _ready:
        return
    with _lock:
        if not _ready:
            app.saas.initialize()
            _ready = True


class handler(app.Handler):
    def do_GET(self):
        _initialize_once()
        super().do_GET()

    def do_POST(self):
        _initialize_once()
        super().do_POST()
