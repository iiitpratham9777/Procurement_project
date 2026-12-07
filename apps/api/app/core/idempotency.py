from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def idempotency_get(db: AsyncSession, key: str) -> dict | None:
    res = await db.execute(
        text("SELECT value FROM idempotency_keys WHERE key = :k"), {"k": key}
    )
    row = res.first()
    return row[0] if row else None


async def idempotency_put(db: AsyncSession, key: str, value: dict) -> None:
    await db.execute(
        text(
            "INSERT INTO idempotency_keys (key, value) VALUES (:k, :v) "
            "ON CONFLICT (key) DO NOTHING"
        ),
        {"k": key, "v": value},
    )
