"""Anonymize expired, non-won leads.

Default mode is a safe dry run:

    python scripts/purge_expired_leads.py

Apply changes:

    python scripts/purge_expired_leads.py --execute
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings
from app.database import SessionLocal
from app.models import BaiduConversion, Lead


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--days", type=int, default=None)
    args = parser.parse_args()

    settings = get_settings()
    retention_days = args.days or settings.data_retention_days
    cutoff = (
        datetime.now(timezone.utc).replace(tzinfo=None)
        - timedelta(days=retention_days)
    )

    async with SessionLocal() as db:
        leads = (
            await db.execute(
                select(Lead).where(
                    Lead.created_at < cutoff,
                    Lead.status != "won",
                    Lead.anonymized_at.is_(None),
                )
            )
        ).scalars().all()

        print(
            f"retention_days={retention_days} cutoff={cutoff.isoformat()} "
            f"candidates={len(leads)}"
        )
        for lead in leads:
            print(f"lead_id={lead.id} created_at={lead.created_at} status={lead.status}")

        if not args.execute:
            print("dry-run only; add --execute to anonymize these records")
            return

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for lead in leads:
            lead.name = "已匿名客户"
            lead.company = "已匿名"
            lead.phone = "已删除"
            lead.email = None
            lead.message = None
            lead.notes = None
            lead.assigned_to = None
            lead.ip_hash = None
            lead.landing_url = None
            lead.bd_vid = None
            lead.utm_source = None
            lead.utm_campaign = None
            lead.utm_term = None
            lead.referrer = None
            lead.status = "lost"
            lead.anonymized_at = now
            events = (
                await db.execute(
                    select(BaiduConversion).where(
                        BaiduConversion.lead_id == lead.id
                    )
                )
            ).scalars().all()
            for event in events:
                event.logid_url = "[redacted]"

        await db.commit()
        print(f"anonymized={len(leads)}")


if __name__ == "__main__":
    asyncio.run(main())
