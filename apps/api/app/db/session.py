from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

_settings = get_settings()

engine = create_async_engine(
    _settings.database_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=5,
    future=True,
)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


def set_session_tenant(session: AsyncSession, organization_id: str) -> None:
    """Set Postgres GUC so RLS policies activate for every transaction of this session.

    Uses the connection handed to the `after_begin` hook (executing on the session
    itself at this point raises "provisioning a new connection"). `set_config(..., true)`
    is transaction-local, so it is re-applied on each new transaction.
    """

    @event.listens_for(session.sync_session, "after_begin")
    def _set_guc(sync_session, transaction, connection):  # noqa: ANN001, ARG001
        connection.execute(
            text("SELECT set_config('app.current_org_id', :org, true)"),
            {"org": organization_id},
        )
