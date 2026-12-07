"""Copy legacy HRY/Ozon leads into the unified leads table.

Usage:

    LEGACY_HRY_DATABASE_URL=mysql+aiomysql://... \
    LEGACY_OZON_DATABASE_URL=mysql+aiomysql://... \
    TARGET_DATABASE_URL=mysql+aiomysql://... \
    python scripts/migrate_legacy_leads.py

The script is idempotent: each copied row is keyed by site + legacy ID.
"""

from __future__ import annotations

import asyncio
import os
import re
import sys
from pathlib import Path

from sqlalchemy import inspect, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings
from app.database import Base
from app.models import Lead


BASE_COLUMNS = (
    "id",
    "name",
    "company",
    "phone",
    "email",
    "market",
    "message",
    "source",
    "status",
    "ip_hash",
    "created_at",
)

ATTRIBUTION_FIELDS = {
    "落地页": "landing_page",
    "搜索关键词": "keyword",
    "百度点击 ID": "bd_vid",
    "UTM Source": "utm_source",
    "UTM Campaign": "utm_campaign",
    "UTM Term": "utm_term",
    "来源页面": "referrer",
}


def parse_attribution(message: str | None) -> dict[str, str]:
    if not message or "[广告归因]" not in message:
        return {}
    found: dict[str, str] = {}
    for line in message.splitlines():
        match = re.match(r"^(落地页|搜索关键词|百度点击 ID|UTM Source|"
                         r"UTM Campaign|UTM Term|来源页面)：(.*)$", line.strip())
        if match and match.group(2).strip():
            found[ATTRIBUTION_FIELDS[match.group(1)]] = match.group(2).strip()
    return found


async def table_columns(engine, table: str) -> set[str]:
    async with engine.connect() as connection:
        return await connection.run_sync(
            lambda sync_connection: {
                column["name"]
                for column in inspect(sync_connection).get_columns(table)
            }
        )


async def migrate_site(
    site: str,
    source_url: str,
    target_session_factory,
) -> tuple[int, int]:
    source_engine = create_async_engine(source_url)
    columns = await table_columns(source_engine, "leads")
    selected_columns = [column for column in BASE_COLUMNS if column in columns]
    optional_columns = [
        "landing_page",
        "keyword",
        "bd_vid",
        "utm_source",
        "utm_campaign",
        "utm_term",
        "referrer",
        "assigned_to",
        "notes",
        "next_follow_up_at",
        "contacted_at",
        "consent_version",
        "updated_at",
    ]
    selected_columns.extend(
        column for column in optional_columns if column in columns
    )

    imported = 0
    skipped = 0
    async with source_engine.connect() as source_connection:
        rows = (
            await source_connection.execute(
                text(
                    f"SELECT {', '.join(selected_columns)} "
                    "FROM leads ORDER BY id"
                )
            )
        ).mappings().all()

    async with target_session_factory() as target_session:
        for row in rows:
            existing = await target_session.scalar(
                select(Lead.id).where(
                    Lead.legacy_source == site,
                    Lead.legacy_id == int(row["id"]),
                )
            )
            if existing:
                skipped += 1
                continue
            attribution = parse_attribution(row.get("message"))
            values = {
                key: row.get(key)
                for key in optional_columns
                if key in row and row.get(key) is not None
            }
            values.update(
                {
                    key: value
                    for key, value in attribution.items()
                    if not values.get(key)
                }
            )
            target_session.add(
                Lead(
                    site=site,
                    name=row["name"],
                    company=row["company"],
                    phone=row["phone"],
                    email=row.get("email"),
                    market=row["market"],
                    message=row.get("message"),
                    source=row.get("source") or f"legacy:{site}",
                    status=row.get("status") or "new",
                    ip_hash=row.get("ip_hash"),
                    created_at=row.get("created_at"),
                    legacy_source=site,
                    legacy_id=int(row["id"]),
                    **values,
                )
            )
            imported += 1
        await target_session.commit()

    await source_engine.dispose()
    return imported, skipped


async def main() -> None:
    settings = get_settings()
    target_url = os.getenv("TARGET_DATABASE_URL", settings.database_url)
    source_urls = {
        "hry": os.getenv("LEGACY_HRY_DATABASE_URL"),
        "ozon": os.getenv("LEGACY_OZON_DATABASE_URL"),
    }
    target_engine = create_async_engine(target_url)
    target_session = async_sessionmaker(target_engine, expire_on_commit=False)

    # Ensure the target schema exists before importing.
    async with target_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    total_imported = 0
    total_skipped = 0
    for site, source_url in source_urls.items():
        if not source_url:
            print(f"{site}: skipped (LEGACY_{site.upper()}_DATABASE_URL not set)")
            continue
        imported, skipped = await migrate_site(site, source_url, target_session)
        total_imported += imported
        total_skipped += skipped
        print(f"{site}: imported={imported} skipped={skipped}")

    await target_engine.dispose()
    print(f"done: imported={total_imported} skipped={total_skipped}")


if __name__ == "__main__":
    asyncio.run(main())
