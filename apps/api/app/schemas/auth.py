from __future__ import annotations

import uuid

from pydantic import BaseModel, Field

from app.db.base import Role


class LoginRequest(BaseModel):
    # Plain str: login is a lookup, not a signup. Strict validation would reject
    # reserved TLDs (e.g. .test) used by the seeded demo accounts.
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=6, max_length=200)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth token type, not a password.


class MeResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: Role
    organization_id: uuid.UUID
