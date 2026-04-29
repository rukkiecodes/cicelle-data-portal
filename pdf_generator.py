"""
PDF data-export generator for users and tailors.
Uses fpdf2 — pure-Python, no system dependencies, works on Vercel.
"""
import datetime

from fpdf import FPDF

import db


# ── Helpers ───────────────────────────────────────────────────────────────────

def _fmt_date(val) -> str:
    if not val:
        return "-"
    return str(val)[:10]


def _fmt_money(val) -> str:
    if val is None:
        return "-"
    try:
        return f"NGN {float(val):,.2f}"
    except Exception:
        return str(val)


def _fmt_money_kobo(val) -> str:
    if val is None:
        return "-"
    try:
        return f"NGN {float(val) / 100:,.2f}"
    except Exception:
        return str(val)


def _safe(val, maxlen: int = 38) -> str:
    if val is None:
        return "-"
    s = str(val).replace("\n", " ")
    return s[:maxlen] if len(s) > maxlen else s


# ── PDF class ─────────────────────────────────────────────────────────────────

class _VicellePDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 15)
        self.set_text_color(37, 99, 235)
        self.cell(0, 9, "Vicelle", border=False, new_x="LMARGIN", new_y="NEXT", align="L")
        self.set_font("Helvetica", "", 9)
        self.set_text_color(100, 116, 139)
        self.set_y(self.get_y() - 9)
        self.cell(0, 9, f"Data Export - {datetime.date.today().strftime('%d %B %Y')}", align="R",
                  new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(226, 232, 240)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(148, 163, 184)
        self.cell(0, 10, f"Page {self.page_no()} | Vicelle Data Portal | vicelleclothing.com", align="C")

    def section_title(self, title: str):
        self.ln(2)
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(15, 23, 42)
        self.set_fill_color(241, 245, 249)
        self.cell(0, 7, f"  {title}", border=False, fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def kv(self, key: str, value):
        val_str = (str(value) if value is not None else "-")[:80]
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(71, 85, 105)
        self.cell(52, 5.5, key + ":", new_x="RIGHT", new_y="TOP")
        self.set_font("Helvetica", "", 9)
        self.set_text_color(15, 23, 42)
        self.cell(self.epw - 52, 5.5, val_str, new_x="LMARGIN", new_y="NEXT")

    def th(self, cols: list):
        self.set_font("Helvetica", "B", 8)
        self.set_fill_color(37, 99, 235)
        self.set_text_color(255, 255, 255)
        for label, w in cols:
            self.cell(w, 6, label, fill=True)
        self.ln()

    def tr(self, cells: list, shade: bool = False):
        self.set_font("Helvetica", "", 8)
        self.set_fill_color(248, 250, 252)
        self.set_text_color(30, 41, 59)
        for val, w in cells:
            self.cell(w, 5.5, _safe(val), fill=shade)
        self.ln()


# ── User PDF ──────────────────────────────────────────────────────────────────

async def generate_user_pdf(user_id: str) -> bytes:
    # ── Queries ───────────────────────────────────────────────────────────────
    users = await db.query("SELECT * FROM users WHERE id = %s", [user_id])
    user  = users[0] if users else {}

    prefs = await db.query("SELECT * FROM user_preferences WHERE user_id = %s", [user_id])
    pref  = prefs[0] if prefs else {}

    delivery = await db.query("SELECT * FROM user_delivery_details WHERE user_id = %s", [user_id])
    deliv    = delivery[0] if delivery else {}

    subs = await db.query("""
        SELECT us.*, sp.name AS plan_name, sp.billing_cycle
        FROM user_subscriptions us
        LEFT JOIN subscription_plans sp ON sp.id = us.plan_id
        WHERE us.user_id = %s ORDER BY us.created_at DESC
    """, [user_id])

    orders = await db.query("""
        SELECT * FROM orders WHERE user_id = %s ORDER BY created_at DESC LIMIT 30
    """, [user_id])

    measurements = await db.query("""
        SELECT * FROM measurements WHERE user_id = %s ORDER BY created_at DESC LIMIT 1
    """, [user_id])

    payments = await db.query("""
        SELECT * FROM payments WHERE user_id = %s ORDER BY created_at DESC LIMIT 30
    """, [user_id])

    wallet     = await db.query("SELECT * FROM user_wallets WHERE user_id = %s", [user_id])
    wallet_row = wallet[0] if wallet else {}

    wallet_txns = await db.query("""
        SELECT * FROM wallet_transactions WHERE user_id = %s ORDER BY created_at DESC LIMIT 20
    """, [user_id])

    referrals = await db.query("""
        SELECT * FROM referral_invites WHERE inviter_user_id = %s ORDER BY created_at DESC
    """, [user_id])

    special_requests = await db.query("""
        SELECT * FROM special_requests WHERE user_id = %s ORDER BY created_at DESC LIMIT 20
    """, [user_id])

    # ── Build PDF ─────────────────────────────────────────────────────────────
    pdf = _VicellePDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Cover block
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 10, user.get("full_name", "Unknown"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 6, "Customer Account - Style-U by Vicelle", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # Profile
    pdf.section_title("Personal Information")
    pdf.kv("Full Name",     user.get("full_name"))
    pdf.kv("Email",         user.get("email"))
    pdf.kv("Phone",         user.get("phone"))
    pdf.kv("Date of Birth", _fmt_date(user.get("date_of_birth")))
    pdf.kv("Gender",        user.get("gender"))
    pdf.kv("Height",        f"{user.get('height')} cm" if user.get("height") else "-")
    pdf.kv("Status",        user.get("status"))
    pdf.kv("Member Since",  _fmt_date(user.get("created_at")))
    pdf.kv("Last Login",    _fmt_date(user.get("last_login_at")))
    pdf.ln(3)

    # Style Preferences
    if pref:
        pdf.section_title("Style Preferences")
        pdf.kv("Clothing Styles", ", ".join(pref.get("clothing_styles") or []) or "-")
        pdf.kv("Preferred Colors", ", ".join(pref.get("colors") or []) or "-")
        pdf.kv("Fabrics",         ", ".join(pref.get("fabrics") or []) or "-")
        pdf.ln(3)

    # Delivery
    if deliv:
        pdf.section_title("Delivery Details")
        pdf.kv("Address",         deliv.get("address"))
        pdf.kv("Phone",           deliv.get("phone"))
        pdf.kv("Landmark",        deliv.get("landmark"))
        pdf.kv("Nearest Bus Stop",deliv.get("nearest_bus_stop"))
        pdf.ln(3)

    # Measurements
    if measurements:
        m = measurements[0]
        pdf.section_title("Body Measurements (cm) - Most Recent")
        fields = [
            ("Neck", m.get("neck")),           ("Chest", m.get("chest")),
            ("Waist", m.get("waist")),          ("Hips", m.get("hips")),
            ("Shoulder Width", m.get("shoulder_width")), ("Sleeve Length", m.get("sleeve_length")),
            ("Inseam", m.get("inseam")),        ("Thigh", m.get("thigh")),
            ("Calf", m.get("calf")),            ("Wrist", m.get("wrist")),
            ("Back Length", m.get("back_length")), ("Weight (kg)", m.get("weight")),
        ]
        for label, val in fields:
            pdf.kv(label, val)
        pdf.kv("Captured By", m.get("captured_by"))
        pdf.kv("Date",        _fmt_date(m.get("created_at")))
        pdf.ln(3)

    # Subscriptions
    if subs:
        pdf.add_page()
        pdf.section_title("Subscription History")
        cols = [("Plan", 52), ("Status", 32), ("Billing", 28), ("Cycle Start", 38), ("Cycle End", 40)]
        pdf.th(cols)
        for i, s in enumerate(subs):
            pdf.tr([
                (s.get("plan_name"), 52),
                (s.get("status"), 32),
                (s.get("billing_cycle"), 28),
                (_fmt_date(s.get("current_cycle_start")), 38),
                (_fmt_date(s.get("current_cycle_end")), 40),
            ], shade=i % 2 == 0)
        pdf.ln(5)

    # Orders
    if orders:
        pdf.section_title("Order History")
        cols = [("Order #", 38), ("Type", 33), ("Status", 55), ("Total", 32), ("Date", 32)]
        pdf.th(cols)
        for i, o in enumerate(orders):
            pdf.tr([
                (o.get("order_number"), 38),
                (o.get("order_type"), 33),
                (str(o.get("status", "")).replace("_", " "), 55),
                (_fmt_money(o.get("total_amount")), 32),
                (_fmt_date(o.get("created_at")), 32),
            ], shade=i % 2 == 0)
        pdf.ln(5)

    # Special Requests
    if special_requests:
        pdf.section_title("Special Requests")
        cols = [("Request #", 38), ("Urgency", 28), ("Status", 38), ("Total Quote", 32), ("Date", 34)        ]
        pdf.th(cols)
        for i, r in enumerate(special_requests):
            pdf.tr([
                (r.get("request_number"), 38),
                (r.get("urgency"), 28),
                (str(r.get("status", "")).replace("_", " "), 38),
                (_fmt_money(r.get("total_quote")), 32),
                (_fmt_date(r.get("created_at")), 34),
            ], shade=i % 2 == 0)
        pdf.ln(5)

    # Payments
    if payments:
        pdf.add_page()
        pdf.section_title("Payment History")
        cols = [("Reference", 52), ("Type", 38), ("Amount", 34), ("Status", 30), ("Date", 36)]
        pdf.th(cols)
        for i, p in enumerate(payments):
            pdf.tr([
                (p.get("paystack_reference"), 52),
                (str(p.get("type", "")).replace("_", " "), 38),
                (_fmt_money(p.get("amount")), 34),
                (p.get("status"), 30),
                (_fmt_date(p.get("created_at")), 36),
            ], shade=i % 2 == 0)
        pdf.ln(5)

    # Wallet
    if wallet_row:
        pdf.section_title("Wallet")
        pdf.kv("Balance",         _fmt_money_kobo(wallet_row.get("balance_kobo", 0)))
        pdf.kv("Virtual Account", wallet_row.get("dva_account_number") or "Not assigned")
        pdf.kv("Account Name",    wallet_row.get("dva_account_name") or "-")
        pdf.kv("Bank",            wallet_row.get("dva_bank_name") or "-")
        pdf.ln(2)

        if wallet_txns:
            pdf.set_font("Helvetica", "B", 9)
            pdf.set_text_color(71, 85, 105)
            pdf.cell(0, 5, "Recent Wallet Transactions:", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
            cols = [("Type", 48), ("Dir", 18), ("Amount", 38), ("Status", 30), ("Date", 36), ("Description", 20)]
            pdf.th(cols)
            for i, t in enumerate(wallet_txns):
                pdf.tr([
                    (str(t.get("type", "")).replace("_", " "), 48),
                    (t.get("direction"), 18),
                    (_fmt_money_kobo(t.get("amount_kobo", 0)), 38),
                    (t.get("status"), 30),
                    (_fmt_date(t.get("created_at")), 36),
                    (t.get("description"), 20),
                ], shade=i % 2 == 0)
            pdf.ln(5)

    # Referrals
    if referrals:
        pdf.section_title("Referrals Sent")
        cols = [("Invite Code", 46), ("Invited Email", 60), ("Status", 38), ("Date", 46)]
        pdf.th(cols)
        for i, r in enumerate(referrals):
            pdf.tr([
                (r.get("invite_code"), 46),
                (r.get("invited_email"), 60),
                (r.get("status"), 38),
                (_fmt_date(r.get("created_at")), 46),
            ], shade=i % 2 == 0)
        pdf.ln(5)

    # Footer note
    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(148, 163, 184)
    pdf.multi_cell(0, 4.5, (
        "This document contains all personal data Vicelle holds about your account, "
        "generated on " + datetime.date.today().strftime("%d %B %Y") + ". "
        "For queries, contact hello@vicelleclothing.com."
    ))

    return bytes(pdf.output())


# ── Tailor PDF ────────────────────────────────────────────────────────────────

async def generate_tailor_pdf(tailor_id: str) -> bytes:
    tailors = await db.query("SELECT * FROM tailors WHERE id = %s", [tailor_id])
    tailor  = tailors[0] if tailors else {}

    jobs = await db.query("""
        SELECT j.*, o.order_number
        FROM jobs j LEFT JOIN orders o ON o.id = j.order_id
        WHERE j.tailor_id = %s ORDER BY j.created_at DESC LIMIT 30
    """, [tailor_id])

    payouts = await db.query("""
        SELECT * FROM payouts WHERE tailor_id = %s ORDER BY created_at DESC LIMIT 20
    """, [tailor_id])

    ratings = await db.query("""
        SELECT * FROM ratings WHERE tailor_id = %s ORDER BY created_at DESC LIMIT 20
    """, [tailor_id])

    pdf = _VicellePDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Cover
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 10, tailor.get("full_name", "Unknown"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 6, "Tailor Account - Stitchd by Vicelle", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # Profile
    pdf.section_title("Personal Information")
    pdf.kv("Full Name",   tailor.get("full_name"))
    pdf.kv("Email",       tailor.get("email"))
    pdf.kv("Phone",       tailor.get("phone"))
    pdf.kv("Status",      tailor.get("status"))
    pdf.kv("Tailor Type", tailor.get("tailor_type"))
    pdf.kv("Specialties", ", ".join(tailor.get("specialties") or []) or "-")
    pdf.kv("Joined",      _fmt_date(tailor.get("created_at")))
    pdf.ln(3)

    pdf.section_title("Performance Metrics")
    pdf.kv("Total Jobs Completed",  tailor.get("total_jobs_completed"))
    pdf.kv("Total Jobs Assigned",   tailor.get("total_jobs_assigned"))
    pdf.kv("On-Time Delivery Rate", f"{tailor.get('on_time_delivery_rate', 0)}%")
    pdf.kv("Average Rating",        tailor.get("average_rating"))
    pdf.kv("Missed Deadlines",      tailor.get("missed_deadlines"))
    pdf.kv("Advance Eligible",      "Yes" if tailor.get("advance_eligible") else "No")
    pdf.ln(3)

    pdf.section_title("Bank Details")
    acct = str(tailor.get("account_number") or "")
    masked = f"****{acct[-4:]}" if len(acct) >= 4 else ("-" if not acct else acct)
    pdf.kv("Bank Name",      tailor.get("bank_name"))
    pdf.kv("Account Name",   tailor.get("account_name"))
    pdf.kv("Account Number", masked)
    pdf.ln(3)

    # Jobs
    if jobs:
        pdf.add_page()
        pdf.section_title("Job History")
        cols = [("Job #", 32), ("Order #", 32), ("Status", 40), ("Commission", 33), ("Due Date", 28), ("Completed", 25)]
        pdf.th(cols)
        for i, j in enumerate(jobs):
            pdf.tr([
                (j.get("job_number"), 32),
                (j.get("order_number"), 32),
                (str(j.get("status", "")).replace("_", " "), 40),
                (_fmt_money(j.get("commission_amount")), 33),
                (_fmt_date(j.get("due_date")), 28),
                (_fmt_date(j.get("completed_at")), 25),
            ], shade=i % 2 == 0)
        pdf.ln(5)

    # Payouts
    if payouts:
        pdf.section_title("Payout History")
        cols = [("Payout #", 42), ("Period Start", 32), ("Period End", 32), ("Amount", 32), ("Status", 27), ("Paid At", 25)]
        pdf.th(cols)
        for i, p in enumerate(payouts):
            pdf.tr([
                (p.get("payout_number"), 42),
                (_fmt_date(p.get("period_start")), 32),
                (_fmt_date(p.get("period_end")), 32),
                (_fmt_money(p.get("total_amount")), 32),
                (p.get("status"), 27),
                (_fmt_date(p.get("paid_at")), 25),
            ], shade=i % 2 == 0)
        pdf.ln(5)

    # Ratings
    if ratings:
        pdf.section_title("Ratings Received")
        cols = [("Score", 28), ("Notes", 120), ("Date", 42)]
        pdf.th(cols)
        for i, r in enumerate(ratings):
            pdf.tr([
                (f"{r.get('score')}/5", 28),
                (r.get("notes"), 120),
                (_fmt_date(r.get("created_at")), 42),
            ], shade=i % 2 == 0)
        pdf.ln(5)

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(148, 163, 184)
    pdf.multi_cell(0, 4.5, (
        "This document contains all personal data Vicelle holds about your tailor account, "
        "generated on " + datetime.date.today().strftime("%d %B %Y") + ". "
        "For queries, contact hello@vicelleclothing.com."
    ))

    return bytes(pdf.output())
