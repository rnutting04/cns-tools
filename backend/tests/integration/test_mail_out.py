import io

import openpyxl
import pytest
from pypdf import PdfReader

from app.models.audit_event import AuditEvent
from app.models.user import UserRole
from tests import factories

pytestmark = pytest.mark.integration


def _body(assoc, **over):
    body = {
        "association_id": str(assoc.id),
        "manager": "Dana Smith",
        "mail_by": "2026-12-28",
        "mailing_affidavit": True,
        "items": [{"name": "Agenda", "pages": 2}],
        "sets": 40,
        "envelope": "Medium",
    }
    return {**body, **over}


@pytest.fixture
def assoc(db_session):
    return factories.create_association(db_session, legal_name="Cordova Villas Condo Assn, Inc.")


class TestAccess:
    def test_employees_are_refused(self, client, as_user, assoc):
        as_user(role=UserRole.employee)
        res = client.post("/api/requests/mail-out/detail-sheet", json=_body(assoc))
        assert res.status_code == 403

    def test_manager_only_for_their_own_associations(self, client, as_user, assoc, db_session):
        manager = as_user(role=UserRole.manager)
        url = "/api/requests/mail-out/billing-worksheet"
        assert client.post(url, json=_body(assoc)).status_code == 403
        factories.assign_manager(db_session, manager, assoc)
        assert client.post(url, json=_body(assoc)).status_code == 200

    def test_unknown_document(self, client, as_user, assoc):
        as_user(role=UserRole.admin)
        res = client.post("/api/requests/mail-out/something", json=_body(assoc))
        assert res.status_code == 422


class TestDownloads:
    def test_detail_sheet_pdf(self, client, as_user, assoc, db_session):
        as_user(role=UserRole.admin)
        res = client.post("/api/requests/mail-out/detail-sheet", json=_body(assoc))
        assert res.status_code == 200, res.text
        assert res.headers["content-type"] == "application/pdf"
        assert (
            'filename="Mail-Out Detail Sheet - Cordova Villas Condo Assn, Inc. 2026-12-28.pdf"'
            in res.headers["content-disposition"]
        )
        fields = PdfReader(io.BytesIO(res.content)).get_fields()
        assert fields["page0_field5"]["/V"] == "Cordova Villas Condo Assn, Inc."
        assert fields["page0_field6"]["/V"] == "Dana Smith"
        assert fields["page0_field7"]["/V"] == "Agenda"

        event = db_session.query(AuditEvent).filter_by(action="request.mail_out.detail_sheet").one()
        assert event.target_id == str(assoc.id)

    def test_billing_worksheet_xlsx(self, client, as_user, assoc, db_session):
        as_user(role=UserRole.admin)
        res = client.post("/api/requests/mail-out/billing-worksheet", json=_body(assoc))
        assert res.status_code == 200, res.text
        assert res.headers["content-type"].startswith("application/vnd.openxmlformats")
        ws = openpyxl.load_workbook(io.BytesIO(res.content)).active
        assert ws["B8"].value == "Cordova Villas Condo Assn, Inc."
        assert ws["C15"].value == 40 and ws["C24"].value == 40
        assert (
            db_session.query(AuditEvent)
            .filter_by(action="request.mail_out.billing_worksheet")
            .count()
            == 1
        )

    def test_items_are_required(self, client, as_user, assoc):
        as_user(role=UserRole.admin)
        res = client.post("/api/requests/mail-out/detail-sheet", json=_body(assoc, items=[]))
        assert res.status_code == 422
