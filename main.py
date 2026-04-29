import datetime as _dt
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.base import BaseHTTPMiddleware

from auth import SESSION_NAME, verify_session_token
from routes import auth_routes, portal_routes

BASE_DIR  = Path(__file__).parent
app       = FastAPI(title="Vicelle Data Portal", docs_url=None, redoc_url=None)

# DP_TEMPLATES_DIR is set by api/index.py before this module is imported.
# Falls back to BASE_DIR/templates for local dev.
_tmpl_dir = os.environ.get("DP_TEMPLATES_DIR") or str(BASE_DIR / "templates")
templates = Jinja2Templates(directory=_tmpl_dir)


def _datefmt(value, fmt="%d %b %Y"):
    if value is None:
        return "—"
    if isinstance(value, (_dt.datetime, _dt.date)):
        return value.strftime(fmt)
    s = str(value)
    return s[:10] if len(s) >= 10 else s


templates.env.filters["datefmt"] = _datefmt
app.state.templates = templates


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        public = ("/login", "/logout", "/favicon")
        if any(path.startswith(p) for p in public):
            return await call_next(request)

        token   = request.cookies.get(SESSION_NAME)
        session = verify_session_token(token)
        if not session:
            return RedirectResponse("/login", status_code=302)

        request.state.session = session
        return await call_next(request)


app.add_middleware(AuthMiddleware)


@app.get("/")
async def root():
    return RedirectResponse("/dashboard", status_code=302)



app.include_router(auth_routes.router)
app.include_router(portal_routes.router)


if __name__ == "__main__":
    import uvicorn
    from config import PORT
    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=True)
