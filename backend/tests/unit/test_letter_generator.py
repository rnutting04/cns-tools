from io import BytesIO

import pytest
from docx import Document

from app.services.letter_generator import generate_letter, replace_placeholders


def _doc(*paragraphs: list[str]) -> Document:
    """A document whose paragraphs are made of exactly the given runs."""
    doc = Document()
    for runs in paragraphs:
        p = doc.add_paragraph()
        for text in runs:
            p.add_run(text)
    return doc


def _texts(doc: Document) -> list[str]:
    return [p.text for p in doc.paragraphs]


def test_placeholder_in_one_run():
    doc = _doc(["Held on {{date_long}}."])
    replace_placeholders(doc, {"date_long": "December 30, 2026"})
    assert _texts(doc) == ["Held on December 30, 2026."]


def test_placeholder_split_across_runs():
    doc = _doc(["Held on {{", "date_long", "}} at 17:03, {", "{street_", "address}}."])
    replace_placeholders(doc, {"date_long": "December 30, 2026", "street_address": "1 Main St"})
    assert _texts(doc) == ["Held on December 30, 2026 at 17:03, 1 Main St."]


def test_replacement_keeps_formatting_of_the_run_it_starts_in():
    doc = _doc(["Dear ", "{{na", "me}}", ","])
    doc.paragraphs[0].runs[1].bold = True
    replace_placeholders(doc, {"name": "Pat"})
    runs = doc.paragraphs[0].runs
    assert [r.text for r in runs] == ["Dear ", "Pat", "", ","]
    assert runs[1].bold


def test_spaces_inside_braces_and_none_value():
    doc = _doc(["A{{ x }}B{{y}}C"])
    replace_placeholders(doc, {"x": 1, "y": None})
    assert _texts(doc) == ["A1BC"]


def test_value_containing_braces_is_not_reprocessed():
    doc = _doc(["{{a}} {{b}}"])
    replace_placeholders(doc, {"a": "{{b}}", "b": "B"})
    assert _texts(doc) == ["{{b}} B"]


def test_missing_value_names_the_field():
    doc = _doc(["On {{", "date_long}} at {{street_address}}"])
    with pytest.raises(ValueError, match="date_long, street_address"):
        replace_placeholders(doc, {})


def test_malformed_placeholder_still_raises():
    doc = _doc(["Oops {{date_long"])
    with pytest.raises(ValueError, match="Malformed placeholder"):
        replace_placeholders(doc, {"date_long": "x"})


def test_tables_and_round_trip():
    doc = _doc(["{{", "a}}"])
    doc.add_table(rows=1, cols=1).cell(0, 0).paragraphs[0].add_run("{{b")
    doc.tables[0].cell(0, 0).paragraphs[0].add_run("}}")
    buf = BytesIO()
    doc.save(buf)
    out = Document(BytesIO(generate_letter(buf.getvalue(), {"a": "A", "b": "B"})))
    assert out.paragraphs[0].text == "A"
    assert out.tables[0].cell(0, 0).text == "B"
