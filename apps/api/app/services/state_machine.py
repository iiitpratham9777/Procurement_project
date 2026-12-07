from __future__ import annotations

from app.core.exceptions import InvalidTransition
from app.db.base import PurchaseRequestStatus as S

_TRANSITIONS: dict[S, set[S]] = {
    S.DRAFT: {S.SUBMITTED, S.CANCELLED},
    S.SUBMITTED: {S.UNDER_REVIEW, S.CANCELLED},
    S.UNDER_REVIEW: {S.AI_PROCESSING, S.CANCELLED},
    S.AI_PROCESSING: {S.PENDING_APPROVAL, S.CANCELLED},
    S.PENDING_APPROVAL: {S.APPROVED, S.REJECTED, S.CANCELLED},
    S.APPROVED: {S.COMPLETED},
    S.REJECTED: {S.DRAFT},
    S.CANCELLED: set(),
    S.COMPLETED: set(),
}


def assert_transition(current: S, target: S) -> None:
    if target not in _TRANSITIONS.get(current, set()):
        raise InvalidTransition(f"Cannot transition {current.value} → {target.value}")
