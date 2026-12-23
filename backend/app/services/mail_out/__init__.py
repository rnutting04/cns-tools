# app/services/mail_out/__init__.py
"""Fill the mail room's two paper forms from one mail-out request.

* Mail-Out Detail Sheet: the fillable PDF the mail room works from.
* Billing Worksheet: the C&S spreadsheet; only quantities (column C) and the
  header are written, so the sheet's own rates and formulas price the job.

Whatever the manager doesn't know (job #, copy-by date, who printed labels,
who completed the mailing) is left blank for the mail room to finish.
"""

import io
from datetime import date
from pathlib import Path

from openpyxl import load_workbook
from pypdf import PdfReader, PdfWriter

from app.schemas.mail_out import MailOutIn, instruction_lines

TEMPLATES = Path(__file__).parent / "templates"
DETAIL_SHEET_TEMPLATE = TEMPLATES / "detail_sheet.pdf"
BILLING_TEMPLATE = TEMPLATES / "billing_worksheet.xlsx"

# ─── Mail-Out Detail Sheet (PDF) ─────────────────────────────────────────────
# The fillable PDF's fields have generated names; this is what each one is.

TODAY = "page0_field1"
MAIL_BY = "page0_field3"
ASSOCIATION = "page0_field5"
MANAGER = "page0_field6"
AFFIDAVIT = "Checkbox_36"
# (item name, # pages, color box, staple box) for rows 1-10
ITEM_ROWS = [
    (f"page0_field{n}", f"page0_field{n + 1}", f"Checkbox_{i + 1}", f"Checkbox_{i + 22}")
    for i, n in enumerate(range(7, 57, 5))
]
TOTAL_PAGES = "page0_field56"
ENVELOPE = {"Small": "Checkbox_12", "Medium": "Checkbox_13", "Large": "Checkbox_14"}
ELECTION_PACKAGES = "Checkbox_16"
RETURN_ENVELOPE = "Checkbox_18"
RETURN_POSTAGE = "Dropdown_1"  # YES / NO
NO_INSTRUCTIONS = "Checkbox_11"
INSTRUCTION_LINES = [f"page0_field{n}" for n in range(68, 80, 2)]
PAPER_ONLY = "Checkbox_19"
PROOFREAD = "Checkbox_21"


def _checked(name: str) -> str:
    # Each checkbox's "on" appearance in this PDF is named after the box.
    return f"/{name}"


def detail_sheet_pdf(req: MailOutIn, *, association: str, today: date) -> bytes:
    values: dict[str, str] = {
        TODAY: today.strftime("%m/%d/%Y"),
        MAIL_BY: req.mail_by.strftime("%m/%d/%Y"),
        ASSOCIATION: association,
        MANAGER: req.manager,
        TOTAL_PAGES: str(req.total_pages),
    }
    boxes: list[str] = []
    if req.mailing_affidavit:
        boxes.append(AFFIDAVIT)
    for item, (name, pages, color, staple) in zip(req.items, ITEM_ROWS, strict=False):
        values[name] = item.name
        values[pages] = str(item.pages)
        if item.color:
            boxes.append(color)
        if item.staple:
            boxes.append(staple)
    if req.envelope:
        boxes.append(ENVELOPE[req.envelope])
    if req.election_packages:
        boxes.append(ELECTION_PACKAGES)
    if req.return_envelope:
        boxes.append(RETURN_ENVELOPE)
        values[RETURN_POSTAGE] = "YES" if req.return_postage else "NO"
    lines = instruction_lines(req.special_instructions)
    if lines:
        values.update(zip(INSTRUCTION_LINES, lines, strict=False))
    else:
        boxes.append(NO_INSTRUCTIONS)
    if req.paper_only:
        boxes.append(PAPER_ONLY)
    if req.proofread:
        boxes.append(PROOFREAD)
    values.update({b: _checked(b) for b in boxes})

    writer = PdfWriter(clone_from=PdfReader(DETAIL_SHEET_TEMPLATE))
    writer.update_page_form_field_values(writer.pages[0], values, auto_regenerate=False)
    writer.set_need_appearances_writer(True)  # viewers redraw the filled fields
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


# ─── Billing Worksheet (xlsx) ────────────────────────────────────────────────

B_MAIL_BY, B_DATE, B_ASSOCIATION, B_ITEMS = "B6", "B7", "B8", "B11"
Q_AFFIDAVIT = "C13"
Q_SETS = "C15"
Q_LABELS = "C16"
Q_WHITE_PAPER = "C17"  # pages per set; the sheet multiplies by # of sets
Q_COLOR_PRINTING = "C20"  # pages per set
Q_ENVELOPE = {"Small": "C23", "Medium": "C24", "Large": "C25"}
Q_ELECTION_PROCESS = "C26"
TOTAL_FORMULA = "E76"


def items_summary(req: MailOutIn) -> str:
    def one(i) -> str:
        return f"{i.name} ({i.pages} pg{'' if i.pages == 1 else 's'})"

    return ", ".join(one(i) for i in req.items)


def billing_worksheet_xlsx(req: MailOutIn, *, association: str, today: date) -> bytes:
    wb = load_workbook(BILLING_TEMPLATE)
    ws = wb.active

    ws[B_MAIL_BY] = req.mail_by
    ws[B_DATE] = today
    ws[B_ASSOCIATION] = association
    ws[B_ITEMS] = items_summary(req)
    if req.mailing_affidavit:
        ws[Q_AFFIDAVIT] = 1
    if req.bw_pages:
        ws[Q_WHITE_PAPER] = req.bw_pages
    if req.color_pages:
        ws[Q_COLOR_PRINTING] = req.color_pages
    if req.sets:
        ws[Q_SETS] = req.sets
        ws[Q_LABELS] = req.sets
        if req.envelope:
            ws[Q_ENVELOPE[req.envelope]] = req.sets * req.envelopes_per_set
        if req.election_packages:
            ws[Q_ELECTION_PROCESS] = req.sets

    # Exported from Google Sheets as "=sum(...)"; Excel wants it upper-case.
    total = ws[TOTAL_FORMULA].value
    if isinstance(total, str):
        ws[TOTAL_FORMULA] = total.upper()
    # The template has no cached results; have Excel price the sheet on open.
    wb.calculation.fullCalcOnLoad = True

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
