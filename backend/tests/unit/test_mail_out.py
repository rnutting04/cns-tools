import io
from datetime import date

import openpyxl
import pytest
from pydantic import ValidationError
from pypdf import PdfReader

from app.schemas.mail_out import MailOutIn
from app.services import mail_out as svc

pytestmark = pytest.mark.unit

TODAY = date(2026, 12, 22)
ASSOC = "Orange Village Condo Assn, Inc."


def _req(**over) -> MailOutIn:
    body = {
        "association_id": "00000000-0000-0000-0000-000000000001",
        "manager": "Dana",
        "mail_by": "2026-12-28",
        "mailing_affidavit": True,
        "items": [
            {"name": "Agenda", "pages": 1},
            {"name": "Proxy", "pages": 1, "staple": True},
            {"name": "Chili Flyer", "pages": 2, "color": True},
        ],
        "sets": 54,
        "envelope": "Small",
        "return_envelope": True,
        "return_postage": False,
        "special_instructions": "",
        "paper_only": True,
        "proofread": True,
    }
    return MailOutIn.model_validate({**body, **over})


def _fields(req: MailOutIn) -> dict[str, object]:
    pdf = svc.detail_sheet_pdf(req, association=ASSOC, today=TODAY)
    return {k: v.get("/V") for k, v in PdfReader(io.BytesIO(pdf)).get_fields().items()}


def _sheet(req: MailOutIn):
    x = svc.billing_worksheet_xlsx(req, association=ASSOC, today=TODAY)
    return openpyxl.load_workbook(io.BytesIO(x)).active


class TestDetailSheet:
    def test_header_items_and_boxes(self):
        f = _fields(_req())
        assert f[svc.TODAY] == "12/22/2026"
        assert f[svc.MAIL_BY] == "12/28/2026"
        assert f[svc.ASSOCIATION] == ASSOC
        assert f[svc.MANAGER] == "Dana"
        assert f[svc.AFFIDAVIT] == "/Checkbox_36"

        (n1, p1, c1, s1), (n2, _, c2, s2), (n3, p3, c3, s3) = svc.ITEM_ROWS[:3]
        assert (f[n1], f[p1], f[n3], f[p3]) == ("Agenda", "1", "Chili Flyer", "2")
        assert f[s2] == f"/{s2}" and f[c3] == f"/{c3}"
        assert f.get(c1) in (None, "/Off") and f.get(s1) in (None, "/Off")
        assert f[svc.TOTAL_PAGES] == "4"

        assert f[svc.ENVELOPE["Small"]] == "/Checkbox_12"
        assert f.get(svc.ENVELOPE["Large"]) in (None, "/Off")
        assert f[svc.RETURN_ENVELOPE] == "/Checkbox_18"
        assert f[svc.RETURN_POSTAGE] == "NO"
        assert f[svc.PAPER_ONLY] == "/Checkbox_19"
        assert f[svc.PROOFREAD] == "/Checkbox_21"

    def test_no_instructions_checks_the_box(self):
        assert _fields(_req())[svc.NO_INSTRUCTIONS] == "/Checkbox_11"

    def test_instructions_go_on_the_lines(self):
        f = _fields(_req(special_instructions="Fold in thirds.\n\nProxy behind agenda."))
        assert f[svc.INSTRUCTION_LINES[0]] == "Fold in thirds."
        assert f[svc.INSTRUCTION_LINES[1]] == "Proxy behind agenda."
        assert f.get(svc.NO_INSTRUCTIONS) in (None, "/Off")

    def test_all_ten_rows_fit(self):
        items = [{"name": f"Item {i}", "pages": i} for i in range(1, 11)]
        f = _fields(_req(items=items))
        name, pages, _, _ = svc.ITEM_ROWS[9]
        assert (f[name], f[pages]) == ("Item 10", "10")
        assert f[svc.TOTAL_PAGES] == "55"


class TestBillingWorksheet:
    def test_shared_answers_fill_the_header_and_quantities(self):
        ws = _sheet(_req())
        assert ws[svc.B_MAIL_BY].value.date() == date(2026, 12, 28)
        assert ws[svc.B_DATE].value.date() == TODAY
        assert ws[svc.B_ASSOCIATION].value == ASSOC
        assert ws[svc.B_ITEMS].value == "Agenda (1 pg), Proxy (1 pg), Chili Flyer (2 pgs)"
        assert ws[svc.Q_AFFIDAVIT].value == 1
        assert ws[svc.Q_SETS].value == 54
        assert ws[svc.Q_LABELS].value == 54
        assert ws[svc.Q_WHITE_PAPER].value == 2
        assert ws[svc.Q_COLOR_PRINTING].value == 2
        assert ws["C23"].value == 108  # one mailing + one return envelope per set

    def test_rates_and_formulas_are_the_templates(self):
        ws = _sheet(_req())
        assert ws["D13"].value == 15.0 and ws["E13"].value == "=D13*C13"
        assert ws["E17"].value == "=D17*C17*C15"
        assert ws[svc.TOTAL_FORMULA].value == "=SUM(E13:E75)"

    def test_without_sets_only_per_set_quantities(self):
        ws = _sheet(_req(sets=None, election_packages=True))
        assert ws[svc.Q_WHITE_PAPER].value == 2
        for cell in (svc.Q_SETS, svc.Q_LABELS, "C23", svc.Q_ELECTION_PROCESS):
            assert ws[cell].value is None

    def test_no_affidavit_no_return_envelope(self):
        ws = _sheet(_req(mailing_affidavit=False, return_envelope=False, envelope="Large"))
        assert ws[svc.Q_AFFIDAVIT].value is None
        assert ws["C25"].value == 54 and ws["C23"].value is None


class TestValidation:
    def test_needs_an_item(self):
        with pytest.raises(ValidationError):
            _req(items=[])

    def test_at_most_ten_items(self):
        with pytest.raises(ValidationError):
            _req(items=[{"name": "x", "pages": 1}] * 11)

    def test_instructions_must_fit_six_lines(self):
        with pytest.raises(ValidationError):
            _req(special_instructions="\n".join(f"line {i}" for i in range(7)))

    def test_postage_only_with_a_return_envelope(self):
        assert _req(return_envelope=False, return_postage=True).return_postage is False
