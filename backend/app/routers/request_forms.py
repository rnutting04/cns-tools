# app/routers/request_forms.py
"""Staff request forms (coupon ordering, emergency check, bank account update).

Each submission becomes one email to that form's recipient list (see
app/config/request_forms.py) with replies going to the submitter, plus a
receipt to the submitter. Nothing is stored beyond an audit-log entry.
"""

import base64
import os
from datetime import date, datetime
from decimal import Decimal
from html import escape
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import request_forms as cfg
from app.database import get_db
from app.dependencies import require_manager_or_admin
from app.models.association import Association, UserAssociation
from app.models.user import User, UserRole
from app.schemas.request_forms import (
    BankUpdateIn,
    CouponOrderIn,
    EmergencyCheckIn,
    RequestSubmitted,
)
from app.services.audit import log_event
from app.services.email import layout
from app.services.email.sender import EmailAttachment

router = APIRouter(
    prefix="/requests", tags=["requests"], dependencies=[Depends(require_manager_or_admin)]
)

ET = ZoneInfo("America/New_York")

Rows = list[tuple[str, str]]


# ─── Formatting ──────────────────────────────────────────────────────────────


def _money(v: Decimal) -> str:
    return f"${v:,.2f}"


def _date(d: date) -> str:
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def _when(dt: datetime) -> str:
    hour = dt.strftime("%I").lstrip("0")
    return f"{dt.strftime('%A')}, {_date(dt.date())} at {hour}:{dt.strftime('%M %p')} ET"


def _today() -> date:
    return datetime.now(ET).date()


def _name(u: User) -> str:
    return f"{u.fname} {u.lname}".strip()


# ─── Shared steps ────────────────────────────────────────────────────────────


def _association(db: Session, user: User, association_id: UUID) -> Association:
    assoc = (
        db.query(Association)
        .filter(Association.id == association_id, Association.is_active.is_(True))
        .first()
    )
    if not assoc:
        raise HTTPException(status_code=404, detail="Association not found")
    if user.role == UserRole.manager:
        linked = (
            db.query(UserAssociation)
            .filter(
                UserAssociation.user_id == user.id,
                UserAssociation.association_id == assoc.id,
            )
            .first()
        )
        if not linked:
            raise HTTPException(status_code=403, detail="You aren't assigned to this association")
    return assoc


def _submit(
    db: Session,
    user: User,
    *,
    kind: str,
    title: str,
    assoc: Association,
    recipients: list[str],
    rows: Rows,
    test_recipients: list[str],
    attachments: list[EmailAttachment] | None = None,
) -> RequestSubmitted:
    """Email the request to `recipients` (one email), send the submitter a
    receipt, and audit it.

    With `test_recipients` (super admins only) the request goes to those
    addresses instead, tagged [TEST]; the real list is not emailed.
    """
    from app.services.email.tasks import send_email_task

    test = bool(test_recipients)
    if test:
        if user.role != UserRole.super_admin:
            raise HTTPException(status_code=403, detail="Only super admins can send test requests")
        real = recipients
        recipients = list(dict.fromkeys(a.lower() for a in test_recipients))

    today = _today()
    subject = f"{title} for {assoc.legal_name} – {today.strftime('%m/%d/%Y')}"
    if test:
        subject = f"[TEST] {subject}"
    submitter = [
        ("Submitted by", _name(user)),
        ("Email", user.email),
        ("Submitted on", _date(today)),
        ("Association", assoc.legal_name),
    ]
    answers = layout.details(submitter + rows)
    files = (
        layout.paragraph(
            "Attached: " + ", ".join(escape(a["filename"]) for a in attachments),
            muted=True,
        )
        if attachments
        else ""
    )
    test_note = (
        layout.callout(
            "<b>Test send.</b> This request would normally go to "
            f"{escape(', '.join(real))}. Only the test address(es) received it."
        )
        if test
        else ""
    )

    staff_html = layout.render(
        preheader=f"{title} from {_name(user)} for {assoc.legal_name}",
        title=subject,
        blocks=[
            test_note,
            layout.heading(title),
            layout.paragraph(
                f"<b>{escape(_name(user))}</b> submitted this request for "
                f"<b>{escape(assoc.legal_name)}</b>."
            ),
            answers,
            files,
        ],
        footer_note="Sent from the Requests page in C&amp;S Tools.",
        reply_hint=False,
    )
    receipt_html = layout.render(
        preheader=f"Your {title.lower()} was sent.",
        title=f"Received: {subject}",
        blocks=[
            layout.heading("Your request was submitted"),
            layout.paragraph(
                f"Hi {escape(user.fname)}, your <b>{escape(title.lower())}</b> for "
                f"<b>{escape(assoc.legal_name)}</b> was sent to "
                f"{escape(', '.join(recipients))}. Here is what you submitted:"
            ),
            answers,
            files,
        ],
        footer_note="Keep this email as your record of the request.",
        reply_hint=False,
    )

    # Shows as "Ryan Nutting via C&S Tools"; no reply is expected.
    send_email_task.delay(
        recipients, subject, staff_html, from_name=_name(user), attachments=attachments or None
    )
    send_email_task.delay(user.email, f"Received: {subject}", receipt_html)

    log_event(
        db,
        actor=user,
        action=f"request.{kind}" + (".test" if test else ""),
        target_type="association",
        target_id=str(assoc.id),
        metadata={
            "subject": subject,
            "recipients": recipients,
            "attachments": [a["filename"] for a in attachments or []],
        },
    )
    db.commit()
    return RequestSubmitted(subject=subject, sent_to=recipients, receipt_to=user.email, test=test)


# ─── Forms ───────────────────────────────────────────────────────────────────


@router.post("/coupon-order", response_model=RequestSubmitted)
def coupon_order(
    body: CouponOrderIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_admin),
) -> RequestSubmitted:
    assoc = _association(db, current_user, body.association_id)
    rows: Rows = [
        ("Name of bank", body.bank),
        ("Type of assessment", body.assessment_type),
        ("New assessment amount per coupon", _money(body.amount_per_coupon)),
        ("No. of coupons per unit or lot", str(body.coupons_per_unit)),
        ("Date first coupon begins", _date(body.first_coupon_date)),
        ("Frequency", body.frequency),
        ("Grace period for late fee message", f"{body.grace_period_days} days"),
        ("Late fee amount", _money(body.late_fee_amount)),
        ("Interest %", body.interest or "None"),
        ("Comments", body.comments),
    ]
    return _submit(
        db,
        current_user,
        kind="coupon_order",
        title="Coupon Order",
        assoc=assoc,
        recipients=cfg.COUPON_ORDER_RECIPIENTS,
        rows=rows,
        test_recipients=body.test_recipients,
    )


@router.post("/emergency-check", response_model=RequestSubmitted)
def emergency_check(
    data: str = Form(..., description="The form fields as JSON (EmergencyCheckIn)"),
    invoice: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_admin),
) -> RequestSubmitted:
    try:
        body = EmergencyCheckIn.model_validate_json(data)
    except ValidationError as exc:
        raise RequestValidationError(exc.errors(include_url=False)) from None

    attachments: list[EmailAttachment] = []
    if invoice is not None and invoice.filename:
        # The invoice is a PDF, attached to the email that goes to accounting.
        if not invoice.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="The invoice must be a PDF")
        content = invoice.file.read(cfg.INVOICE_MAX_BYTES + 1)
        if len(content) > cfg.INVOICE_MAX_BYTES:
            raise HTTPException(status_code=413, detail="Invoice must be 10 MB or smaller")
        if not content.lstrip()[:5] == b"%PDF-":
            raise HTTPException(status_code=400, detail="That file isn't a readable PDF")
        attachments.append(
            {
                "filename": os.path.basename(invoice.filename),
                "content": base64.b64encode(content).decode("ascii"),
            }
        )

    assoc = _association(db, current_user, body.association_id)
    rows: Rows = [
        ("Name of A/P processor", body.ap_processor),
        ("Bank account type", body.bank_account_type),
        ("Amount of check", _money(body.amount)),
        ("Expense account(s) to post to", body.expense_accounts),
        ("Payable to", body.payable_to),
        ("Mailing address for check", body.mailing_address),
        ("Date & time needed", _when(body.needed_by)),
        ("Invoice handling", body.invoice_handling),
        ("Comments", body.comments),
    ]
    return _submit(
        db,
        current_user,
        kind="emergency_check",
        title="Emergency Check Request",
        assoc=assoc,
        recipients=cfg.EMERGENCY_CHECK_RECIPIENTS,
        rows=rows,
        test_recipients=body.test_recipients,
        attachments=attachments,
    )


@router.post("/bank-update", response_model=RequestSubmitted)
def bank_update(
    body: BankUpdateIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_admin),
) -> RequestSubmitted:
    assoc = _association(db, current_user, body.association_id)
    rows: Rows = [
        ("Update is for", ", ".join(body.update_types)),
        ("Bank", body.bank),
        ("New account type / CD amount and term", body.new_account_details),
        ("Name of controlling person", body.controlling_person),
    ]
    for i, s in enumerate(body.signers, start=1):
        lines = [s.name, s.title, s.email or "", s.phone]
        rows.append((f"Signer #{i}", "\n".join(x for x in lines if x)))
    if not body.signers:
        rows.append(("New signers", "None listed"))
    return _submit(
        db,
        current_user,
        kind="bank_update",
        title="Bank Account Update",
        assoc=assoc,
        recipients=cfg.BANK_UPDATE_RECIPIENTS,
        rows=rows,
        test_recipients=body.test_recipients,
    )
