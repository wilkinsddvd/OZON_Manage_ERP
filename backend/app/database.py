from collections.abc import AsyncIterator

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from .config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
engine = create_async_engine(
    settings.database_url,
    pool_recycle=1800,
)
SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


def _existing_lead_columns(connection: AsyncConnection) -> set[str]:
    def inspect_columns(sync_connection):
        inspector = inspect(sync_connection)
        if "leads" not in inspector.get_table_names():
            return set()
        return {column["name"] for column in inspector.get_columns("leads")}

    return connection.run_sync(inspect_columns)


async def _upgrade_legacy_lead_table(connection: AsyncConnection) -> None:
    if connection.dialect.name != "mysql":
        return

    existing = await _existing_lead_columns(connection)
    additions = {
        "site": "VARCHAR(16) NOT NULL DEFAULT 'hry'",
        "landing_page": "VARCHAR(200) NULL",
        "landing_url": "VARCHAR(1024) NULL",
        "keyword": "VARCHAR(200) NULL",
        "bd_vid": "VARCHAR(200) NULL",
        "utm_source": "VARCHAR(200) NULL",
        "utm_campaign": "VARCHAR(200) NULL",
        "utm_term": "VARCHAR(200) NULL",
        "referrer": "VARCHAR(500) NULL",
        "assigned_to": "VARCHAR(80) NULL",
        "notes": "TEXT NULL",
        "next_follow_up_at": "DATETIME NULL",
        "contacted_at": "DATETIME NULL",
        "updated_at": (
            "DATETIME NULL DEFAULT CURRENT_TIMESTAMP "
            "ON UPDATE CURRENT_TIMESTAMP"
        ),
        "consent_version": "VARCHAR(40) NULL",
        "consented_at": "DATETIME NULL",
        "privacy_policy_url": "VARCHAR(500) NULL",
        "anonymized_at": "DATETIME NULL",
        "legacy_source": "VARCHAR(16) NULL",
        "legacy_id": "INT NULL",
    }
    for column, definition in additions.items():
        if column not in existing:
            await connection.execute(
                text(f"ALTER TABLE leads ADD COLUMN {column} {definition}")
            )


async def _upgrade_user_account_table(connection: AsyncConnection) -> None:
    if connection.dialect.name != "mysql":
        return

    def has_onboarding_column(sync_connection) -> bool:
        inspector = inspect(sync_connection)
        if "user_accounts" not in inspector.get_table_names():
            return False
        return any(
            column["name"] == "onboarding_completed"
            for column in inspector.get_columns("user_accounts")
        )

    if not await connection.run_sync(has_onboarding_column):
        await connection.execute(
            text(
                "ALTER TABLE user_accounts "
                "ADD COLUMN onboarding_completed BOOLEAN "
                "NOT NULL DEFAULT TRUE"
            )
        )


async def init_database() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
        await _upgrade_legacy_lead_table(connection)
        await _upgrade_user_account_table(connection)
