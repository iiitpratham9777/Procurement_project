from app.db.base import Role
from app.security.rbac import Permission, has_permission


def test_approver_can_decide():
    assert has_permission(Role.APPROVER, Permission.APPROVAL_DECIDE)


def test_manager_cannot_decide():
    assert not has_permission(Role.PROCUREMENT_MANAGER, Permission.APPROVAL_DECIDE)


def test_employee_cannot_write_suppliers():
    assert not has_permission(Role.EMPLOYEE, Permission.SUPPLIER_WRITE)


def test_no_ai_role_exists():
    # Paranoia check: only 5 human roles, no "AI" role.
    assert len(Role) == 5
