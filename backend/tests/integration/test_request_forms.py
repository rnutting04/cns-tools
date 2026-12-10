import base64
import json
from datetime import date, timedelta
from unittest.mock import patch

import pytest

from app.config import request_forms as cfg
from app.models.audit_event import AuditEvent
from app.models.user import UserRole
from tests import factories

pytestmark = pytest.mark.integration

SEND = "app.services.email.tasks.send_email_task"


def _coupon(assoc, **over):
    body = {
        "association_id": str(assoc.id),
        "bank": "Truist",
        "assessment_type": "Regular Assessment",
        "amount_per_coupon": "1250.5",
        "coupons_per_unit": 12,
        "first_coupon_date": (date.today() + timedelta(days=30)).isoformat(),
        "frequency": "Monthly",
        "grace_period_days": 15,
        "late_fee_amount": "25",
        "interest": "18%",
        "comments": "",
    }
    return {**body, **over}


def _check(assoc, **over):
    body = {
        "association_id": str(assoc.id),
        "ap_processor": "Desire' Murphy",
        "bank_account_type": "Operating",
        "amount": "980.00",
        "expense_accounts": "6100 Repairs",
        "payable_to": "Ace Plumbing",
        "mailing_address": "1 Main St\nBradenton, FL 34205",
        "needed_by": "2026-12-11T14:30",
        "invoice_handling": "Invoice Has Already Been Submitted",
        "comments": "",
    }
    return {**body, **over}


def _bank(assoc, **over):
    body = {
        "update_types": ["Signature Update"],
        "association_id": str(assoc.id),
        "bank": "Bank of Ozk",
        "new_account_details": "",
        "signers": [
            {"name": "Pat Lee", "title": "President", "email": "pat@example.com", "phone": ""},
            {"name": "", "title": "", "email": "", "phone": ""},
        ],
        "controlling_person": "Pat Lee",
    }
    return {**body, **over}


@pytest.fixture
def assoc(db_session):
    return factories.create_association(db_session, legal_name="Cordova Villas Condo Assn, Inc.")


@pytest.fixture
def send():
    with patch(SEND) as task:
        yield task.delay


class TestAccess:
    def test_employees_are_refused(self, client, as_user, assoc, send):
        as_user(role=UserRole.employee)
        assert client.post("/api/requests/coupon-order", json=_coupon(assoc)).status_code == 403
        assert client.post("/api/requests/bank-update", json=_bank(assoc)).status_code == 403
        send.assert_not_called()

    def test_manager_only_for_their_own_associations(
        self, client, as_user, assoc, db_session, send
    ):
        manager = as_user(role=UserRole.manager)
        res = client.post("/api/requests/coupon-order", json=_coupon(assoc))
        assert res.status_code == 403
        factories.assign_manager(db_session, manager, assoc)
        res = client.post("/api/requests/coupon-order", json=_coupon(assoc))
        assert res.status_code == 200, res.text

    def test_unknown_association(self, client, as_user, send):
        as_user(role=UserRole.admin)
        res = client.post(
            "/api/requests/coupon-order",
            json=_coupon(type("A", (), {"id": "00000000-0000-0000-0000-000000000000"})),
        )
        assert res.status_code == 404


class TestCouponOrder:
    def test_one_email_to_everyone_plus_a_receipt(self, client, as_user, assoc, db_session, send):
        user = as_user(role=UserRole.admin, fname="Ryan", lname="N")
        res = client.post("/api/requests/coupon-order", json=_coupon(assoc))
        assert res.status_code == 200, res.text
        out = res.json()
        assert out["sent_to"] == cfg.COUPON_ORDER_RECIPIENTS
        assert out["subject"].startswith("Coupon Order for Cordova Villas Condo Assn, Inc. – ")

        assert send.call_count == 2
        staff, receipt = send.call_args_list
        to, subject, html = staff.args
        assert to == cfg.COUPON_ORDER_RECIPIENTS  # one email, all recipients
        assert subject == out["subject"]
        assert staff.kwargs["from_name"] == "Ryan N"
        assert "Reply to this email" not in html and "reply to this email" not in html
        assert "$1,250.50" in html and "Monthly" in html and "18%" in html

        assert receipt.args[0] == user.email
        assert receipt.args[1] == f"Received: {subject}"
        assert "$1,250.50" in receipt.args[2]

        event = db_session.query(AuditEvent).filter_by(action="request.coupon_order").one()
        assert event.target_id == str(assoc.id)

    def test_unstarred_fields_may_be_blank(self, client, as_user, assoc, send):
        as_user(role=UserRole.admin)
        body = _coupon(assoc, assessment_type="Special Assessment")
        del body["interest"], body["comments"]
        res = client.post("/api/requests/coupon-order", json=body)
        assert res.status_code == 200, res.text

    def test_starred_fields_are_required(self, client, as_user, assoc, send):
        as_user(role=UserRole.admin)
        body = _coupon(assoc)
        del body["late_fee_amount"]
        assert client.post("/api/requests/coupon-order", json=body).status_code == 422
        send.assert_not_called()

    @pytest.mark.parametrize(
        "over",
        [{"bank": "Chase"}, {"frequency": "Weekly"}, {"amount_per_coupon": "0"}],
    )
    def test_rejects_bad_values(self, client, as_user, assoc, send, over):
        as_user(role=UserRole.admin)
        res = client.post("/api/requests/coupon-order", json=_coupon(assoc, **over))
        assert res.status_code == 422


class TestEmergencyCheck:
    def _post(self, client, body, invoice=None):
        files = {"invoice": invoice} if invoice else None
        return client.post(
            "/api/requests/emergency-check", data={"data": json.dumps(body)}, files=files
        )

    def test_sends_with_the_invoice_attached(self, client, as_user, assoc, send):
        as_user(role=UserRole.admin)
        body = _check(assoc, invoice_handling="Invoice Is Attached")
        res = self._post(client, body, ("inv.pdf", b"%PDF-1.4 invoice", "application/pdf"))
        assert res.status_code == 200, res.text
        staff, receipt = send.call_args_list
        assert staff.args[0] == cfg.EMERGENCY_CHECK_RECIPIENTS
        assert staff.args[1].startswith("Emergency Check Request for ")
        [att] = staff.kwargs["attachments"]
        assert att["filename"] == "inv.pdf"
        assert base64.b64decode(att["content"]) == b"%PDF-1.4 invoice"
        assert "Friday, December 11, 2026 at 2:30 PM ET" in staff.args[2]
        assert "1 Main St<br />Bradenton" in staff.args[2]
        assert "attachments" not in receipt.kwargs  # receipt names the file, doesn't resend it
        assert "inv.pdf" in receipt.args[2]

    def test_invoice_and_comments_are_optional(self, client, as_user, assoc, send):
        as_user(role=UserRole.admin)
        body = _check(
            assoc,
            invoice_handling="Invoice Is Attached",
            bank_account_type="Other - Use Comments Below",
        )
        del body["comments"]
        res = self._post(client, body)
        assert res.status_code == 200, res.text
        assert send.call_args_list[0].kwargs["attachments"] is None

    def test_starred_fields_are_required(self, client, as_user, assoc, send):
        as_user(role=UserRole.admin)
        res = self._post(client, _check(assoc, payable_to=""))
        assert res.status_code == 422
        send.assert_not_called()

    @pytest.mark.parametrize(
        "invoice",
        [
            ("inv.docx", b"PK\x03\x04", "application/octet-stream"),  # not a PDF name
            ("inv.pdf", b"MZ not really a pdf", "application/pdf"),  # PDF name, wrong content
        ],
    )
    def test_invoice_must_be_a_pdf(self, client, as_user, assoc, send, invoice):
        as_user(role=UserRole.admin)
        res = self._post(client, _check(assoc), invoice)
        assert res.status_code == 400
        send.assert_not_called()


class TestBankUpdate:
    def test_blank_signers_are_dropped(self, client, as_user, assoc, send):
        as_user(role=UserRole.admin)
        res = client.post("/api/requests/bank-update", json=_bank(assoc))
        assert res.status_code == 200, res.text
        staff = send.call_args_list[0]
        assert staff.args[0] == cfg.BANK_UPDATE_RECIPIENTS
        html = staff.args[2]
        assert "Signer #1" in html and "Signer #2" not in html
        assert "pat@example.com" in html

    def test_update_type_is_optional_controlling_person_is_not(self, client, as_user, assoc, send):
        as_user(role=UserRole.admin)
        res = client.post("/api/requests/bank-update", json=_bank(assoc, update_types=[]))
        assert res.status_code == 200, res.text
        res = client.post("/api/requests/bank-update", json=_bank(assoc, controlling_person=""))
        assert res.status_code == 422

    def test_at_most_five_signers(self, client, as_user, assoc, send):
        as_user(role=UserRole.admin)
        signers = [{"name": f"S{i}"} for i in range(6)]
        res = client.post("/api/requests/bank-update", json=_bank(assoc, signers=signers))
        assert res.status_code == 422


class TestTestMode:
    def test_super_admin_sends_only_to_chosen_addresses(
        self, client, as_user, assoc, db_session, send
    ):
        me = as_user(role=UserRole.super_admin)
        body = _coupon(assoc, test_recipients=["Me@Example.com", "me@example.com"])
        res = client.post("/api/requests/coupon-order", json=body)
        assert res.status_code == 200, res.text
        out = res.json()
        assert out["test"] is True
        assert out["sent_to"] == ["me@example.com"]
        assert out["subject"].startswith("[TEST] Coupon Order for ")

        staff, receipt = send.call_args_list
        assert staff.args[0] == ["me@example.com"]  # real list not emailed
        assert "would normally go to" in staff.args[2]
        assert cfg.COUPON_ORDER_RECIPIENTS[0] in staff.args[2]
        assert receipt.args[0] == me.email
        assert db_session.query(AuditEvent).filter_by(action="request.coupon_order.test").count()

    def test_test_mode_works_on_the_multipart_form(self, client, as_user, assoc, send):
        as_user(role=UserRole.super_admin)
        body = _check(assoc, test_recipients=["qa@example.com"])
        res = client.post(
            "/api/requests/emergency-check",
            data={"data": json.dumps(body)},
            files={"invoice": ("inv.pdf", b"%PDF-1.7", "application/pdf")},
        )
        assert res.status_code == 200, res.text
        staff = send.call_args_list[0]
        assert staff.args[0] == ["qa@example.com"]
        assert staff.kwargs["attachments"][0]["filename"] == "inv.pdf"

    @pytest.mark.parametrize("role", [UserRole.admin, UserRole.manager])
    def test_refused_for_everyone_else(self, client, as_user, assoc, db_session, send, role):
        user = as_user(role=role)
        factories.assign_manager(db_session, user, assoc)
        body = _bank(assoc, test_recipients=["me@example.com"])
        assert client.post("/api/requests/bank-update", json=body).status_code == 403
        send.assert_not_called()
