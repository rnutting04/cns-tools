# app/schemas/mail_out.py
"""Mail-out request: the answers shared by the Mail-Out Detail Sheet and the
Billing Worksheet. The manager answers once; both documents are filled from it.
"""

import textwrap
from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

MAX_ITEMS = 10  # rows on the detail sheet
MAX_INSTRUCTION_LINES = 6  # lines under SPECIFIC INSTRUCTIONS

EnvelopeSize = Literal["Small", "Medium", "Large"]


class _Model(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class MailOutItem(_Model):
    name: str = Field(min_length=1, max_length=80)
    pages: int = Field(ge=1, le=999)
    color: bool = False
    staple: bool = False


class MailOutIn(_Model):
    association_id: UUID
    manager: str = Field(min_length=1, max_length=100)
    mail_by: date
    mailing_affidavit: bool = False
    items: list[MailOutItem] = Field(min_length=1, max_length=MAX_ITEMS)
    sets: int | None = Field(default=None, ge=1, le=100_000)
    envelope: EnvelopeSize | None = None
    return_envelope: bool = False
    return_postage: bool = False
    election_packages: bool = False
    special_instructions: str = Field(default="", max_length=1000)
    paper_only: bool = False  # mail only to owners not signed up for electronic receipt
    proofread: bool = False

    @field_validator("special_instructions")
    @classmethod
    def _fits(cls, v: str) -> str:
        if len(instruction_lines(v)) > MAX_INSTRUCTION_LINES:
            raise ValueError(
                f"Special instructions must fit on {MAX_INSTRUCTION_LINES} lines of the sheet"
            )
        return v

    @model_validator(mode="after")
    def _postage_needs_envelope(self) -> "MailOutIn":
        if not self.return_envelope:
            self.return_postage = False
        return self

    # ── Derived values both documents use ────────────────────────────────────

    @property
    def total_pages(self) -> int:
        return sum(i.pages for i in self.items)

    @property
    def color_pages(self) -> int:
        return sum(i.pages for i in self.items if i.color)

    @property
    def bw_pages(self) -> int:
        return self.total_pages - self.color_pages

    @property
    def envelopes_per_set(self) -> int:
        return 2 if self.return_envelope else 1


INSTRUCTION_LINE_CHARS = 105  # what fits on one line of the sheet at 9pt


def instruction_lines(text: str) -> list[str]:
    """Wrap the instructions onto the sheet's lines, keeping the user's line breaks."""
    lines: list[str] = []
    for para in text.splitlines():
        if para.strip():
            lines.extend(textwrap.wrap(para, INSTRUCTION_LINE_CHARS) or [""])
    return lines
