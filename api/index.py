import logging
import os
import sys

_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_CURRENT_DIR)
_BACKEND_DIR = os.path.join(_ROOT_DIR, "backend")

for _path in (_CURRENT_DIR, _ROOT_DIR, _BACKEND_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

logger = logging.getLogger(__name__)

if not os.getenv("SUPABASE_URL") or not (
    os.getenv("SUPABASE_KEY") or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
):
    logger.info("Vercel entrypoint: SUPABASE_URL/SUPABASE_KEY not set; SQLite /tmp fallback active.")

if not os.getenv("GEMINI_API_KEY"):
    logger.info("Vercel entrypoint: GEMINI_API_KEY not set; deterministic fallback active.")

# Export FastAPI ASGI app directly for Vercel's Python runtime
from main import app  # noqa: E402, F401
