from __future__ import annotations

import uuid
from dataclasses import dataclass

from app.db.base import Role


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Authenticated user's tenancy scope. NEVER constructed from request body."""

    organization_id: uuid.UUID
    user_id: uuid.UUID
    role: Role

    def is_super_admin(self) -> bool:
        return self.role == Role.SUPER_ADMIN
