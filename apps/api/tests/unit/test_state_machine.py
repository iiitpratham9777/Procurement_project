import pytest

from app.core.exceptions import InvalidTransition
from app.db.base import PurchaseRequestStatus as S
from app.services.state_machine import assert_transition


def test_valid_flow():
    assert_transition(S.DRAFT, S.SUBMITTED)
    assert_transition(S.SUBMITTED, S.UNDER_REVIEW)
    assert_transition(S.UNDER_REVIEW, S.AI_PROCESSING)
    assert_transition(S.AI_PROCESSING, S.PENDING_APPROVAL)
    assert_transition(S.PENDING_APPROVAL, S.APPROVED)


def test_invalid_skips():
    with pytest.raises(InvalidTransition):
        assert_transition(S.DRAFT, S.APPROVED)
    with pytest.raises(InvalidTransition):
        assert_transition(S.DRAFT, S.PENDING_APPROVAL)
    with pytest.raises(InvalidTransition):
        assert_transition(S.APPROVED, S.DRAFT)


def test_employee_cannot_approve_purchase_request():
    """Authorization: only APPROVER role has Permission.APPROVAL_DECIDE."""
    from app.db.base import Role
    from app.security.rbac import Permission, has_permission

    assert not has_permission(Role.EMPLOYEE, Permission.APPROVAL_DECIDE)
    assert has_permission(Role.APPROVER, Permission.APPROVAL_DECIDE)


def test_ai_cannot_finalize_purchase_order():
    """No role except APPROVER has PO_FINALIZE; there is no 'AI' role at all,
    so AI cannot pass RBAC regardless of tool permissions."""
    from app.db.base import Role
    from app.security.rbac import Permission, has_permission

    for role in [
        Role.EMPLOYEE,
        Role.PROCUREMENT_MANAGER,
        Role.ORGANIZATION_ADMIN,
        Role.SUPER_ADMIN,
    ]:
        assert not has_permission(role, Permission.PO_FINALIZE)
