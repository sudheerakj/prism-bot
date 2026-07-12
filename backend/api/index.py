"""
Vercel Python function entrypoint. Vercel's Python runtime auto-detects an ASGI app named
`app` in this file and serves it — no adapter needed. All requests routed here (see
../vercel.json) still carry their original path (e.g. /api/customers), which is what
app.main's routers are already mounted under, so nothing else needs to change.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app  # noqa: E402
