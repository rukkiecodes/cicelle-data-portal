"""
Session management and password verification for the data portal.

Users log in with their 6-digit passcode (plain text, as in the mobile app).
Tailors log in with email + bcrypt password (same credentials as the tailor app).
Sessions are HMAC-signed tokens stored in an httpOnly cookie.
"""
import base64
import hashlib
import hmac
import json
import time

import bcrypt

from config import SESSION_SECRET, SESSION_NAME  # noqa: F401


def make_session_token(user_id: str, user_type: str, email: str, name: str) -> str:
    payload = json.dumps({
        "id":    user_id,
        "type":  user_type,
        "email": email,
        "name":  name,
        "ts":    time.time(),
    }, separators=(",", ":"))
    data = base64.urlsafe_b64encode(payload.encode()).decode()
    sig  = hmac.new(SESSION_SECRET.encode(), data.encode(), hashlib.sha256).hexdigest()
    return f"{data}.{sig}"


def verify_session_token(token: str | None) -> dict | None:
    if not token or "." not in token:
        return None
    data, sig = token.rsplit(".", 1)
    expected = hmac.new(SESSION_SECRET.encode(), data.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        payload = json.loads(base64.urlsafe_b64decode(data).decode())
        return payload
    except Exception:
        return None


def verify_bcrypt_password(plain: str, hashed: str) -> bool:
    """Compare a plain-text password against a bcrypt hash (for tailors)."""
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False
