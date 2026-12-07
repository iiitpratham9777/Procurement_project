from __future__ import annotations

from enum import StrEnum

from app.db.base import Role


class Permission(StrEnum):
    ORG_MANAGE = "org.manage"
    USER_MANAGE = "user.manage"
    POLICY_MANAGE = "policy.manage"
    PR_CREATE = "pr.create"
    PR_VIEW_OWN = "pr.view.own"
    PR_VIEW_ALL = "pr.view.all"
    PR_TRANSITION = "pr.transition"
    SUPPLIER_READ = "supplier.read"
    SUPPLIER_WRITE = "supplier.write"
    DOC_UPLOAD = "doc.upload"
    WORKFLOW_START = "workflow.start"
    WORKFLOW_VIEW = "workflow.view"
    APPROVAL_DECIDE = "approval.decide"
    PO_FINALIZE = "po.finalize"
    TOOL_EXECUTE = "tool.execute"
    AI_OBS_VIEW = "ai.obs.view"
    AUDIT_VIEW = "audit.view"


_RBAC: dict[Role, set[Permission]] = {
    Role.SUPER_ADMIN: {Permission.ORG_MANAGE},
    Role.ORGANIZATION_ADMIN: {
        Permission.USER_MANAGE,
        Permission.POLICY_MANAGE,
        Permission.PR_CREATE,
        Permission.PR_VIEW_OWN,
        Permission.PR_VIEW_ALL,
        Permission.PR_TRANSITION,
        Permission.SUPPLIER_READ,
        Permission.SUPPLIER_WRITE,
        Permission.DOC_UPLOAD,
        Permission.WORKFLOW_START,
        Permission.WORKFLOW_VIEW,
        Permission.AI_OBS_VIEW,
        Permission.AUDIT_VIEW,
    },
    Role.PROCUREMENT_MANAGER: {
        Permission.PR_CREATE,
        Permission.PR_VIEW_OWN,
        Permission.PR_VIEW_ALL,
        Permission.PR_TRANSITION,
        Permission.SUPPLIER_READ,
        Permission.SUPPLIER_WRITE,
        Permission.DOC_UPLOAD,
        Permission.WORKFLOW_START,
        Permission.WORKFLOW_VIEW,
        Permission.TOOL_EXECUTE,
        Permission.AI_OBS_VIEW,
    },
    Role.APPROVER: {
        Permission.PR_CREATE,
        Permission.PR_VIEW_OWN,
        Permission.PR_VIEW_ALL,
        Permission.SUPPLIER_READ,
        Permission.WORKFLOW_VIEW,
        Permission.APPROVAL_DECIDE,
        Permission.PO_FINALIZE,
        Permission.AI_OBS_VIEW,
    },
    Role.EMPLOYEE: {
        Permission.PR_CREATE,
        Permission.PR_VIEW_OWN,
        Permission.SUPPLIER_READ,
        Permission.DOC_UPLOAD,
    },
}


def has_permission(role: Role, perm: Permission) -> bool:
    return perm in _RBAC.get(role, set())
