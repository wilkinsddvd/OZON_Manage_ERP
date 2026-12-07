from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import httpx
from sqlalchemy import select

from .config import get_settings
from .database import SessionLocal
from .models import BaiduConversion, Lead


logger = logging.getLogger("ozon_manager.baidu_conversion")
settings = get_settings()

EVENT_TYPES = {"form", "qualified", "deal"}


def conversion_type_for_event(event_type: str) -> int | None:
    raw_value = {
        "form": settings.baidu_ocpc_form_type,
        "qualified": settings.baidu_ocpc_valid_type,
        "deal": settings.baidu_ocpc_deal_type,
    }.get(event_type, "")
    try:
        return int(raw_value) if raw_value.strip() else None
    except ValueError:
        return None


def build_logid_url(lead: Lead) -> str:
    candidate = (lead.landing_url or "").strip()
    if not candidate:
        path = lead.landing_page or "/"
        candidate = f"{settings.public_base_url.rstrip('/')}/{path.lstrip('/')}"

    parsed = urlparse(candidate)
    if not parsed.scheme or not parsed.netloc:
        parsed = urlparse(settings.public_base_url)
        path = lead.landing_page or "/"
        candidate = (
            f"{settings.public_base_url.rstrip('/')}/{path.lstrip('/')}"
        )
        parsed = urlparse(candidate)

    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if lead.bd_vid:
        query["bd_vid"] = lead.bd_vid
    return urlunparse(
        (
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            urlencode(query),
            parsed.fragment,
        )
    )


async def report_baidu_conversion(
    lead_id: int,
    event_type: str,
    *,
    force: bool = False,
) -> dict:
    if event_type not in EVENT_TYPES:
        raise ValueError("不支持的百度转化事件")

    async with SessionLocal() as db:
        lead = await db.get(Lead, lead_id)
        if not lead:
            raise ValueError("线索不存在")

        new_type = conversion_type_for_event(event_type)
        event = await db.scalar(
            select(BaiduConversion).where(
                BaiduConversion.lead_id == lead_id,
                BaiduConversion.event_type == event_type,
            )
        )
        if not event:
            event = BaiduConversion(
                lead_id=lead_id,
                event_type=event_type,
                new_type=new_type,
                logid_url=build_logid_url(lead),
                status="pending",
            )
            db.add(event)
            await db.flush()
        elif event.status == "success" and not force:
            return {"status": "success", "message": "该转化已成功回传"}

        event.new_type = new_type
        event.logid_url = build_logid_url(lead)

        skip_reason = ""
        if not settings.baidu_ocpc_enabled:
            skip_reason = "百度转化回传未启用"
        elif not settings.baidu_ocpc_token.strip():
            skip_reason = "未配置 BAIDU_OCPC_TOKEN"
        elif new_type is None:
            skip_reason = f"未配置 {event_type} 转化类型编码"
        elif not lead.bd_vid:
            skip_reason = "线索缺少 bd_vid"

        if skip_reason:
            event.status = "skipped"
            event.error_message = skip_reason
            event.sent_at = datetime.now(timezone.utc).replace(tzinfo=None)
            await db.commit()
            return {"status": "skipped", "message": skip_reason}

        event.status = "pending"
        event.error_message = None
        await db.commit()

        payload = {
            "token": settings.baidu_ocpc_token,
            "conversionTypes": [
                {
                    "logidUrl": event.logid_url,
                    "newType": new_type,
                    "convertTime": int(datetime.now(timezone.utc).timestamp()),
                    "isConvert": 1,
                }
            ],
        }
        retries = max(1, settings.baidu_ocpc_retry_count)
        last_error = ""
        for attempt in range(1, retries + 1):
            event.attempt_count = attempt
            try:
                async with httpx.AsyncClient(
                    timeout=settings.baidu_ocpc_timeout_seconds
                ) as client:
                    response = await client.post(
                        settings.baidu_ocpc_api_url,
                        json=payload,
                        headers={"Content-Type": "application/json; charset=UTF-8"},
                    )
                event.http_status = response.status_code
                response.raise_for_status()
                data = response.json()
                header = data.get("header", {})
                status_code = int(header.get("status", 2))
                event.response_body = response.text[:4000]
                if status_code == 0:
                    event.status = "success"
                    event.error_message = None
                elif status_code == 1:
                    event.status = "partial"
                    event.error_message = str(
                        header.get("errors") or "百度转化部分成功"
                    )
                else:
                    event.status = "failed"
                    event.error_message = str(
                        header.get("desc")
                        or header.get("errors")
                        or f"百度返回 status={status_code}"
                    )
                if status_code != 4:
                    break
                last_error = event.error_message or "百度服务异常"
            except (httpx.HTTPError, ValueError, TypeError) as exc:
                last_error = str(exc)
                event.status = "failed"
                event.error_message = last_error[:4000]
            if attempt < retries:
                await asyncio.sleep(min(2 ** (attempt - 1), 8))

        event.sent_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await db.commit()
        if event.status != "success" and not event.error_message:
            event.error_message = last_error or "百度转化回传失败"
            await db.commit()
        return {
            "status": event.status,
            "message": event.error_message or "百度转化回传成功",
            "attempt_count": event.attempt_count,
        }
