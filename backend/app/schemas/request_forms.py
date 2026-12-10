# app/schemas/request_forms.py
"""Staff request forms: coupon ordering, emergency check, bank account update.

Only the fields marked (*) on the original website forms are required;
everything else may be left blank.
"""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.config import request_forms as cfg


def _one_of(value: str, choices: list[str], what: str) -> str:
    if value not in choices:
        raise ValueError(f"{what} must be one of: {', '.join(choices)}")
    return value


class _Form(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class _Request(_Form):
    # Super admins only: send to these addresses instead of the form's real
    # recipient list, to try a form out. Refused for anyone else.
    test_recipients: list[EmailStr] = Field(default_factory=list, max_length=10)


class CouponOrderIn(_Request):
    association_id: UUID
    bank: str
    assessment_type: str
    amount_per_coupon: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    coupons_per_unit: int = Field(ge=1, le=500)
    first_coupon_date: date
    frequency: str
    grace_period_days: int = Field(ge=0, le=365)
    late_fee_amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    interest: str = Field(default="", max_length=50)
    comments: str = Field(default="", max_length=5000)

    @field_validator("bank")
    @classmethod
    def _bank(cls, v: str) -> str:
        return _one_of(v, cfg.COUPON_BANKS, "Bank")

    @field_validator("assessment_type")
    @classmethod
    def _assessment(cls, v: str) -> str:
        return _one_of(v, cfg.ASSESSMENT_TYPES, "Type of assessment")

    @field_validator("frequency")
    @classmethod
    def _frequency(cls, v: str) -> str:
        return _one_of(v, cfg.COUPON_FREQUENCIES, "Frequency")


class EmergencyCheckIn(_Request):
    association_id: UUID
    ap_processor: str
    bank_account_type: str
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    expense_accounts: str = Field(min_length=1, max_length=2000)
    payable_to: str = Field(min_length=1, max_length=200)
    mailing_address: str = Field(min_length=1, max_length=1000)
    needed_by: datetime  # Eastern wall time, as picked in the form
    invoice_handling: str
    comments: str = Field(default="", max_length=5000)

    @field_validator("ap_processor")
    @classmethod
    def _processor(cls, v: str) -> str:
        return _one_of(v, cfg.AP_PROCESSORS, "A/P processor")

    @field_validator("bank_account_type")
    @classmethod
    def _account(cls, v: str) -> str:
        return _one_of(v, cfg.BANK_ACCOUNT_TYPES, "Bank account type")

    @field_validator("invoice_handling")
    @classmethod
    def _invoice(cls, v: str) -> str:
        return _one_of(v, cfg.INVOICE_HANDLING, "Invoice handling")


class Signer(_Form):
    name: str = Field(default="", max_length=200)
    title: str = Field(default="", max_length=200)
    email: EmailStr | None = None
    phone: str = Field(default="", max_length=50)

    @field_validator("email", mode="before")
    @classmethod
    def _blank_email(cls, v: object) -> object:
        return None if isinstance(v, str) and not v.strip() else v

    def is_blank(self) -> bool:
        return not (self.name or self.title or self.email or self.phone)


class BankUpdateIn(_Request):
    update_types: list[str] = Field(default_factory=list)
    association_id: UUID
    bank: str
    new_account_details: str = Field(default="", max_length=5000)
    signers: list[Signer] = Field(default_factory=list, max_length=cfg.MAX_SIGNERS)
    controlling_person: str = Field(min_length=1, max_length=200)

    @field_validator("update_types")
    @classmethod
    def _types(cls, v: list[str]) -> list[str]:
        for t in v:
            _one_of(t, cfg.BANK_UPDATE_TYPES, "Update type")
        return [t for t in cfg.BANK_UPDATE_TYPES if t in v]  # dedupe, fixed order

    @field_validator("bank")
    @classmethod
    def _bank(cls, v: str) -> str:
        return _one_of(v, cfg.BANK_UPDATE_BANKS, "Bank")

    @field_validator("signers")
    @classmethod
    def _drop_blank(cls, v: list[Signer]) -> list[Signer]:
        return [s for s in v if not s.is_blank()]


class RequestSubmitted(BaseModel):
    subject: str
    sent_to: list[str]
    receipt_to: str
    test: bool = False
