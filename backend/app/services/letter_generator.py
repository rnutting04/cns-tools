# app/services/letter_generator.py
import re
from io import BytesIO
from typing import Any

from docx import Document

_PLACEHOLDER = re.compile(r"\{\{\s*(\w+)\s*\}\}")


def _replace_in_paragraph(paragraph, field_values: dict[str, Any]) -> None:
    """Fill {{key}} tokens in one paragraph.

    Word often splits a token across several runs (spell-check marks, an edit
    in the middle, a formatting change), e.g. "{{", "date_long", "}}". So the
    match is made on the paragraph's joined text and each replacement is
    written into the run where the token starts, with the token's characters
    removed from any later runs it spans. That run's formatting is kept.
    """
    runs = paragraph.runs
    texts = [run.text for run in runs]
    full_text = "".join(texts)
    if "{{" not in full_text:
        return

    starts: list[int] = []
    pos = 0
    for t in texts:
        starts.append(pos)
        pos += len(t)
    lengths = [len(t) for t in texts]

    missing: list[str] = []
    # Right to left, so edits never shift the offsets of tokens still to do.
    for match in reversed(list(_PLACEHOLDER.finditer(full_text))):
        key = match.group(1)
        if key not in field_values:
            missing.append(key)
            continue
        value = field_values[key]
        value = "" if value is None else str(value)
        s, e = match.span()
        first = True
        for i, (st, ln) in enumerate(zip(starts, lengths, strict=True)):
            if st + ln <= s or st >= e:
                continue
            a, b = max(s, st) - st, min(e, st + ln) - st
            texts[i] = texts[i][:a] + (value if first else "") + texts[i][b:]
            first = False

    for run, text in zip(runs, texts, strict=True):
        if run.text != text:
            run.text = text

    if missing:
        names = ", ".join(sorted(set(missing)))
        raise ValueError(f"No value for placeholder(s) {names} in: {''.join(texts)}")
    # Judge the template's own text, so a filled-in value containing "{{"
    # isn't mistaken for a broken token.
    if "{{" in _PLACEHOLDER.sub("", full_text):
        raise ValueError(f"Malformed placeholder in: {full_text}")


def replace_placeholders(doc: Document, field_values: dict[str, Any]) -> Document:
    """Replace all {{placeholder}} tokens in paragraphs and table cells."""
    # Body paragraphs
    for para in doc.paragraphs:
        _replace_in_paragraph(para, field_values)

    # Table cells
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    _replace_in_paragraph(para, field_values)

    # Headers and footers
    for section in doc.sections:
        for header_para in section.header.paragraphs:
            _replace_in_paragraph(header_para, field_values)
        for footer_para in section.footer.paragraphs:
            _replace_in_paragraph(footer_para, field_values)
        for first_header_para in section.first_page_header.paragraphs:
            _replace_in_paragraph(first_header_para, field_values)
        for first_footer_para in section.first_page_footer.paragraphs:
            _replace_in_paragraph(first_footer_para, field_values)

    return doc


def generate_letter(template_bytes: bytes, field_values: dict[str, Any]) -> bytes:
    """Load a .docx from bytes, replace placeholders, return resulting bytes."""
    doc = Document(BytesIO(template_bytes))
    replace_placeholders(doc, field_values)
    output = BytesIO()
    doc.save(output)
    return output.getvalue()
