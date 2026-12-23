# app/routers/mail_out.py
"""Mail-out request: one set of answers fills both the Mail-Out Detail Sheet
(PDF) and the Billing Worksheet (xlsx), downloaded separately. Nothing is
stored beyond an audit-log entry per download.
"""

import re
from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_manager_or_admin
from app.models.user import User
from app.routers.request_forms import _association, _today
from app.schemas.mail_out import MailOutIn
from app.services import mail_out
from app.services.audit import log_event

router = APIRouter(
    prefix="/requests/mail-out",
    tags=["requests"],
    dependencies=[Depends(require_manager_or_admin)],
)

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

Document = Literal["detail-sheet", "billing-worksheet"]


def _safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9 &.,'-]+", "", name).strip() or "Association"


@router.post("/{document}")
def download(
    document: Document,
    body: MailOutIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_admin),
) -> Response:
    assoc = _association(db, current_user, body.association_id)
    today = _today()
    stem = f"{_safe(assoc.legal_name)} {body.mail_by.isoformat()}"

    if document == "detail-sheet":
        content = mail_out.detail_sheet_pdf(body, association=assoc.legal_name, today=today)
        filename, media_type = f"Mail-Out Detail Sheet - {stem}.pdf", "application/pdf"
    else:
        content = mail_out.billing_worksheet_xlsx(body, association=assoc.legal_name, today=today)
        filename, media_type = f"Billing Worksheet - {stem}.xlsx", XLSX

    log_event(
        db,
        actor=current_user,
        action=f"request.mail_out.{document.replace('-', '_')}",
        target_type="association",
        target_id=str(assoc.id),
        metadata={"mail_by": body.mail_by.isoformat(), "items": len(body.items)},
    )
    db.commit()
    return Response(
        content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
