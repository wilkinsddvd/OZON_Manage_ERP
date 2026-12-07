from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from xml.etree import ElementTree

import httpx
from fastapi import APIRouter, Depends, Query

from .config import get_settings
from .errors import AppError
from .models import UserAccount
from .schemas import ExchangeRateResponse
from .user_auth import require_user


router = APIRouter(prefix="/api")
settings = get_settings()

_CACHE_LOCK = asyncio.Lock()
_CACHED_RATE: tuple[float, ExchangeRateResponse] | None = None


def parse_cbr_cny_rate(xml_text: str) -> tuple[float, str]:
    root = ElementTree.fromstring(xml_text)
    official_date = root.attrib.get("Date", "").strip()
    for currency in root.findall("Valute"):
        if currency.findtext("CharCode", "").strip() != "CNY":
            continue
        nominal = int(currency.findtext("Nominal", "1").replace(",", "."))
        value = float(currency.findtext("Value", "0").replace(",", "."))
        if nominal <= 0 or value <= 0:
            break
        return value / nominal, official_date
    raise ValueError("CBR response does not contain a valid CNY rate")


async def _fetch_cbr_rate() -> ExchangeRateResponse:
    headers = {
        "Accept": "application/xml,text/xml",
        "User-Agent": "OzonManager/2.0",
    }
    timeout = httpx.Timeout(settings.exchange_rate_timeout_seconds)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        response = await client.get(settings.exchange_rate_api_url, headers=headers)
        response.raise_for_status()
    rub_per_cny, official_date = parse_cbr_cny_rate(response.text)
    return ExchangeRateResponse(
        base_currency="CNY",
        quote_currency="RUB",
        cny_per_rub=round(1 / rub_per_cny, 8),
        rub_per_cny=round(rub_per_cny, 6),
        official_date=official_date,
        source_name="俄罗斯央行 CBR",
        source_url="https://www.cbr.ru/currency_base/daily/",
        fetched_at=datetime.now(timezone.utc),
        cached=False,
        update_frequency="CBR 官方汇率按工作日每日更新",
        notice="该汇率适合估算；Ozon 最终结算汇率以平台财务账单为准。",
    )


async def get_exchange_rate(
    *,
    force_refresh: bool = False,
) -> ExchangeRateResponse:
    global _CACHED_RATE
    now = time.monotonic()
    async with _CACHE_LOCK:
        if (
            not force_refresh
            and _CACHED_RATE
            and _CACHED_RATE[0] > now
        ):
            return _CACHED_RATE[1].model_copy(update={"cached": True})
    try:
        rate = await _fetch_cbr_rate()
    except (httpx.HTTPError, ValueError, ElementTree.ParseError) as exc:
        async with _CACHE_LOCK:
            if _CACHED_RATE:
                return _CACHED_RATE[1].model_copy(update={"cached": True})
        raise AppError(
            status_code=503,
            code="EXCHANGE_RATE_UNAVAILABLE",
            message="实时汇率暂时不可用，请稍后重试",
        ) from exc
    async with _CACHE_LOCK:
        _CACHED_RATE = (
            time.monotonic() + settings.exchange_rate_cache_seconds,
            rate,
        )
    return rate


@router.get(
    "/workbench/exchange-rate",
    response_model=ExchangeRateResponse,
)
async def exchange_rate(
    refresh: bool = Query(default=False),
    _: UserAccount = Depends(require_user),
) -> ExchangeRateResponse:
    return await get_exchange_rate(force_refresh=refresh)
