"""Who manages each association named in a combined report.

The report prints its own spelling of the name ("Mar Cove Condominium",
"1500 State Street Condo"), so it's matched against each association's
legal name and short (filter) name: exactly, then allowing one OCR slip or
a name the report cut short, then by the report name starting with the
short name ("Mar Cove Condo" -> "Mar Cove").
"""

from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy.orm import Session, joinedload

from app.models.association import Association, UserAssociation

from .batch import _name_key, _numbering, same_association

# Short names shorter than this ("Cove") are too likely to be a prefix of
# another association's name to match on their own.
_MIN_PREFIX = 5


def _candidates(db: Session) -> list[tuple[Association, str | None]]:
    rows = (
        db.query(Association)
        .options(joinedload(Association.managers).joinedload(UserAssociation.user))
        .all()
    )
    out = []
    for a in rows:
        link = a.managers[0] if a.managers else None
        user = link.user if link else None
        out.append((a, f"{user.fname} {user.lname}".strip() if user else None))
    return out


def _match(name: str, cands: list[tuple[Association, str | None]]) -> str | None:
    key = _name_key(name)
    if not key:
        return None
    names = [(m, n) for a, m in cands for n in (a.legal_name, a.filter_name) if n]
    for m, n in names:
        if _name_key(n) == key:
            return m
    for m, n in names:
        if same_association(name, n):
            return m
    best: tuple[int, str | None] | None = None
    for a, m in cands:
        fk = _name_key(a.filter_name or "")
        if (
            len(fk) >= _MIN_PREFIX
            and key.startswith(fk)
            and _numbering(name) == _numbering(a.filter_name)
            and (best is None or len(fk) > best[0])
        ):
            best = (len(fk), m)
    return best[1] if best else None


def managers_for(db: Session, names: Iterable[str]) -> dict[str, str | None]:
    """{report name: manager's full name, or None if unmatched/unassigned}."""
    cands = _candidates(db)
    return {n: _match(n, cands) for n in set(names)}
