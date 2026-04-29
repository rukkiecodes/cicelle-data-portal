import os
from pathlib import Path
from dotenv import load_dotenv

_here = Path(__file__).parent
load_dotenv(_here / ".env")
load_dotenv(_here / "../../server/.env", override=False)

# Supabase / PostgreSQL (Supabase session-mode pooler)
DB_HOST     = os.environ.get("SUPERBASE_POOL_HOST", "")
DB_PORT     = int(os.environ.get("SUPERBASE_POOL_PORT", 5432))
DB_NAME     = os.environ.get("SUPERBASE_POOL_DATABASE", "postgres")
DB_USER     = os.environ.get("SUPERBASE_POOL_USER", "")
DB_PASSWORD = os.environ.get("SUPERBASE_DB_PASSWORD", "")

# Session cookie
SESSION_SECRET = os.environ.get("SESSION_SECRET", "vdp-secret-change-in-production")
SESSION_NAME   = "vdp_session"

PORT = int(os.environ.get("DATA_PORTAL_PORT", 8004))
