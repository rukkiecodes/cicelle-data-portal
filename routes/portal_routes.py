import io

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse

from auth import SESSION_NAME
from pdf_generator import generate_tailor_pdf, generate_user_pdf

router = APIRouter()


def _tmpl(request: Request):
    return request.app.state.templates


def _session(request: Request) -> dict:
    return getattr(request.state, "session", {})


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return _tmpl(request).TemplateResponse(
        request,
        "dashboard.html",
        {"session": _session(request)},
    )


@router.get("/download")
async def download_data(request: Request):
    from fastapi.responses import PlainTextResponse
    import traceback
    session   = _session(request)
    user_id   = session["id"]
    user_type = session["type"]
    name      = session.get("name", "user")

    try:
        if user_type == "user":
            pdf_bytes = await generate_user_pdf(user_id)
        else:
            pdf_bytes = await generate_tailor_pdf(user_id)
    except Exception:
        return PlainTextResponse(traceback.format_exc(), status_code=500)

    safe_name = name.lower().replace(" ", "-")
    filename  = f"vicelle-data-{safe_name}.pdf"

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/delete", response_class=HTMLResponse)
async def delete_confirm_page(request: Request):
    return _tmpl(request).TemplateResponse(
        request,
        "confirm_delete.html",
        {"session": _session(request), "error": ""},
    )


@router.post("/delete")
async def delete_account(request: Request, confirm_email: str = Form(...)):
    session   = _session(request)
    user_id   = session["id"]
    user_type = session["type"]
    email     = session["email"]

    if confirm_email.strip().lower() != email.strip().lower():
        return _tmpl(request).TemplateResponse(
            request,
            "confirm_delete.html",
            {"session": session, "error": "Email does not match. Please type your email address exactly."},
        )

    anon_email = f"deleted_{user_id}@deleted.vicelle.com"

    if user_type == "user":
        statements = [
            ("DELETE FROM notifications        WHERE user_id = %s", [user_id]),
            ("DELETE FROM suggested_styles     WHERE user_id = %s", [user_id]),
            ("DELETE FROM user_saved_tailors   WHERE user_id = %s", [user_id]),
            ("DELETE FROM wallet_transactions  WHERE user_id = %s", [user_id]),
            ("DELETE FROM user_wallets         WHERE user_id = %s", [user_id]),
            ("DELETE FROM user_saved_cards     WHERE user_id = %s", [user_id]),
            ("DELETE FROM user_preferences     WHERE user_id = %s", [user_id]),
            ("DELETE FROM user_delivery_details WHERE user_id = %s", [user_id]),
            ("DELETE FROM user_payment_methods WHERE user_id = %s", [user_id]),
            ("""
                UPDATE users SET
                  full_name          = 'Deleted User',
                  email              = %s,
                  phone              = NULL,
                  activation_code    = NULL,
                  profile_photo_url  = NULL,
                  studio_photos      = '[]',
                  date_of_birth      = NULL,
                  gender             = NULL,
                  height             = NULL,
                  status             = 'deleted',
                  is_deleted         = TRUE,
                  deleted_at         = NOW()
                WHERE id = %s
            """, [anon_email, user_id]),
        ]
    else:
        statements = [
            ("DELETE FROM notifications WHERE tailor_id = %s", [user_id]),
            ("""
                UPDATE tailors SET
                  full_name              = 'Deleted Tailor',
                  email                  = %s,
                  phone                  = NULL,
                  password_hash          = '',
                  profile_photo_url      = NULL,
                  bank_name              = NULL,
                  account_number         = NULL,
                  account_name           = NULL,
                  reset_token            = NULL,
                  reset_token_expires_at = NULL,
                  kyc_docs               = '{}',
                  status                 = 'terminated',
                  is_deleted             = TRUE,
                  deleted_at             = NOW()
                WHERE id = %s
            """, [anon_email, user_id]),
        ]

    import db
    await db.execute_many(statements)

    resp = RedirectResponse("/login?deleted=1", status_code=302)
    resp.delete_cookie(SESSION_NAME)
    return resp
