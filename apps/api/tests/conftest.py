from __future__ import annotations

import asyncio
import os

import pytest

# Ensure test DB URL exists for repo tests; create_test_database.sh handles creation.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://procurement:procurement@localhost:5432/procurement_test",
)


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"
