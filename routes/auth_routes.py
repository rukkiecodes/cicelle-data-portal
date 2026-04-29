from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from auth import make_session_token, SESSION_NAME, verify_bcrypt_password
import db

router = APIRouter()


def _tmpl(request: Request):
    return request.app.state.templates


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, deleted: str = ""):
    return _tmpl(request).TemplateResponse(
        request,
        "login.html",
        {"error": "", "deleted": deleted == "1", "prefill_type": "user", "prefill_email": ""},
    )


@router.post("/login")
async def login_submit(
    request: Request,
    user_type:  str = Form(...),
    email:      str = Form(""),
    credential: str = Form(...),
):
    error = ""
    token = None

    try:
        if user_type == "user":
            rows = await db.query(
                """
                SELECT id, full_name, email, status
                FROM users
                WHERE activation_code = %s AND is_deleted = FALSE
                """,
                [credential.strip()],
            )
            if not rows:
                error = "Incorrect passcode. Use the same 6-digit code from the Style-U app."
            else:
                u = rows[0]
                if u["status"] in ("deleted", "suspended"):
                    error = "Your account cannot be accessed."
                else:
                    token = make_session_token(str(u["id"]), "user", u["email"], u["full_name"])

        elif user_type == "tailor":
            rows = await db.query(
                """
                SELECT id, full_name, email, password_hash, status
                FROM tailors
                WHERE LOWER(email) = LOWER(%s) AND is_deleted = FALSE
                """,
                [email.strip()],
            )
            if not rows:
                error = "No tailor account found with that email address."
            else:
                t = rows[0]
                if t["status"] == "terminated":
                    error = "Your tailor account has been terminated."
                elif verify_bcrypt_password(credential, t["password_hash"] or ""):
                    token = make_session_token(str(t["id"]), "tailor", t["email"], t["full_name"])
                else:
                    error = "Incorrect password."
        else:
            error = "Invalid request."

    except Exception as exc:
        error = f"Service error — could not reach database: {exc}"

    if token:
        resp = RedirectResponse("/dashboard", status_code=302)
        resp.set_cookie(
            SESSION_NAME, token,
            httponly=True, samesite="lax",
            max_age=60 * 60 * 24,  # 24 h
        )
        return resp

    return _tmpl(request).TemplateResponse(
        request,
        "login.html",
        {"error": error, "deleted": False, "prefill_type": user_type, "prefill_email": email},
    )


@router.get("/logout")
async def logout():
    resp = RedirectResponse("/login", status_code=302)
    resp.delete_cookie(SESSION_NAME)
    return resp
