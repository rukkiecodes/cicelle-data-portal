import sys, os
from pathlib import Path

# Project root is one level up from api/
_root = Path(__file__).parent.parent
sys.path.insert(0, str(_root))

# Templates live alongside this file — guaranteed to be in the lambda bundle
os.environ.setdefault("DP_TEMPLATES_DIR", str(Path(__file__).parent / "templates"))

from main import app  # noqa: E402  — Vercel picks up `app` as the ASGI handler
