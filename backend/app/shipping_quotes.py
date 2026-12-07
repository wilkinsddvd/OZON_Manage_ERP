from __future__ import annotations

import asyncio
import json
import time
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx
from fastapi import APIRouter, Depends, status

from .config import get_settings
from .errors import AppError
from .models import UserAccount
from .schemas import (
    ShippingCarrierQuote,
    ShippingQuotePlan,
    ShippingQuoteRequest,
    ShippingQuoteResponse,
)
from .user_auth import require_user


router = APIRouter(prefix="/api")
settings = get_settings()

_CACHE_MAX_ITEMS = 128
_CACHE: OrderedDict[str, tuple[float, ShippingQuoteResponse]] = OrderedDict()
_CACHE_LOCK = asyncio.Lock()


@dataclass(frozen=True)
class OglRateCard:
    base_pickup_cny: float
    base_door_cny: float
    pickup_per_kg_cny: float
    door_per_kg_cny: float
    weight_min_kg: float
    weight_max_kg: float
    goods_value_min_rub: float
    goods_value_max_rub: float
    uses_volumetric_weight: bool = False


OGL_RATE_CARDS: dict[str, OglRateCard] = {
    "extra small": OglRateCard(
        2.90, 2.90, 24.70, 24.70, 0.01, 0.5, 1, 1_500
    ),
    "budget": OglRateCard(
        22.25, 22.25, 16.40, 16.40, 0.501, 35, 1, 1_500
    ),
    "small": OglRateCard(
        15.48, 15.48, 24.20, 24.20, 0.01, 2, 1_501, 7_000
    ),
    "big": OglRateCard(
        34.82, 34.82, 16.40, 16.40, 2.001, 35, 1_501, 7_000, True
    ),
    "premium small": OglRateCard(
        21.28, 21.28, 24.20, 24.20, 0.01, 5, 7_001, 250_000
    ),
    "premium big": OglRateCard(
        59.97, 59.97, 22.20, 22.20, 5.001, 35, 7_001, 250_000, True
    ),
}


def _optional_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def _enrich_ogl_plan(
    plan: ShippingQuotePlan,
    payload: ShippingQuoteRequest | None,
) -> ShippingQuotePlan:
    if not plan.category_en or payload is None:
        return plan
    card = OGL_RATE_CARDS.get(plan.category_en.strip().lower())
    if card is None:
        return plan

    actual_weight = payload.package_weight_g / 1000
    volume_weight: float | None = None
    if card.uses_volumetric_weight:
        volume_weight = round(
            payload.length_cm * payload.width_cm * payload.height_cm / 12_000,
            6,
        )
    billing_weight = (
        max(actual_weight, volume_weight or 0)
        if card.uses_volumetric_weight
        else actual_weight
    )
    pickup_price = round(
        card.base_pickup_cny + billing_weight * card.pickup_per_kg_cny,
        2,
    )
    door_price = round(
        card.base_door_cny + billing_weight * card.door_per_kg_cny,
        2,
    )

    if card.uses_volumetric_weight:
        charge_by = (
            "体积重计费"
            if (volume_weight or 0) > actual_weight
            else "实重计费"
        )
        billing_rule = "实重与体积重取较大值"
        billing_formula = (
            "到点/到门价格 = 基础价 + max(实重, 长×宽×高÷12000) × 每公斤价格"
        )
    else:
        charge_by = "实重计费"
        billing_rule = "实重计费"
        billing_formula = "到点/到门价格 = 基础价 + 实重 × 每公斤价格"

    return plan.model_copy(
        update={
            "pickup_price": pickup_price,
            "door_price": door_price,
            "pickup_base_price_cny": card.base_pickup_cny,
            "door_base_price_cny": card.base_door_cny,
            "pickup_price_per_kg_cny": card.pickup_per_kg_cny,
            "door_price_per_kg_cny": card.door_per_kg_cny,
            "actual_weight_kg": actual_weight,
            "volume_weight_kg": volume_weight,
            "billing_weight_kg": billing_weight,
            "charge_by": charge_by,
            "billing_rule": billing_rule,
            "billing_formula": billing_formula,
            "transit_time": plan.transit_time or "13-17",
            "weight_min_kg": card.weight_min_kg,
            "weight_max_kg": card.weight_max_kg,
            "goods_value_min_rub": card.goods_value_min_rub,
            "goods_value_max_rub": card.goods_value_max_rub,
            "max_side_cm": 200,
            "max_side_sum_cm": 600,
            "volume_divisor": 12_000
            if card.uses_volumetric_weight
            else None,
        }
    )


def normalize_upstream_rows(
    rows: list[dict[str, Any]],
    payload: ShippingQuoteRequest | None = None,
) -> list[ShippingCarrierQuote]:
    carriers: list[ShippingCarrierQuote] = []
    for row in rows:
        carrier_brand = _optional_text(row.get("carrierBrand"))
        if not carrier_brand:
            continue
        plans: list[ShippingQuotePlan] = []
        for item in row.get("plans") or []:
            pickup_price = _optional_float(item.get("pickupPrice"))
            door_price = _optional_float(item.get("doorPrice"))
            if pickup_price is None and door_price is None:
                continue
            mode = _optional_text(item.get("mode")) or "Unknown"
            service_type = _optional_text(item.get("serviceType")) or mode
            plan = ShippingQuotePlan(
                quote_id=_optional_int(item.get("quoteId")),
                mode=mode,
                service_type=service_type,
                category_en=_optional_text(item.get("categoryEn")),
                category_cn=_optional_text(item.get("categoryCn")),
                pickup_price=pickup_price,
                door_price=door_price,
                actual_weight_kg=_optional_float(item.get("actualWeightKg")),
                volume_weight_kg=_optional_float(item.get("volumeWeightKg")),
                billing_weight_kg=_optional_float(item.get("billingWeightKg")),
                charge_by=_optional_text(item.get("chargeBy")),
                billing_rule=_optional_text(item.get("billingRule")),
                billing_formula=_optional_text(item.get("billingFormula")),
                transit_time=_optional_text(item.get("transitTime")),
            )
            if carrier_brand.upper() == "OGL":
                plan = _enrich_ogl_plan(plan, payload)
            plans.append(plan)
        if plans:
            carriers.append(
                ShippingCarrierQuote(
                    carrier_brand=carrier_brand,
                    plans=plans,
                )
            )
    return carriers


def _cache_key(payload: ShippingQuoteRequest) -> str:
    return json.dumps(
        payload.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
    )


async def _read_cache(
    key: str,
    *,
    allow_stale: bool = False,
) -> ShippingQuoteResponse | None:
    async with _CACHE_LOCK:
        cached = _CACHE.get(key)
        if not cached:
            return None
        expires_at, response = cached
        if allow_stale or expires_at > time.monotonic():
            _CACHE.move_to_end(key)
            return response.model_copy(
                update={
                    "cached": True,
                    "stale": expires_at <= time.monotonic(),
                }
            )
        return None


async def _write_cache(key: str, response: ShippingQuoteResponse) -> None:
    async with _CACHE_LOCK:
        _CACHE[key] = (
            time.monotonic() + settings.shipping_quote_cache_seconds,
            response,
        )
        _CACHE.move_to_end(key)
        while len(_CACHE) > _CACHE_MAX_ITEMS:
            _CACHE.popitem(last=False)


async def _fetch_upstream(payload: ShippingQuoteRequest) -> ShippingQuoteResponse:
    request_body = {
        "carrierBrand": payload.carrier_brand or "",
        "goodsValueCny": payload.goods_value_cny,
        "cnyPerRub": payload.cny_per_rub,
        "packageWeightG": payload.package_weight_g,
        "lengthCm": payload.length_cm,
        "widthCm": payload.width_cm,
        "heightCm": payload.height_cm,
        "showAllPlans": True,
    }
    headers = {
        "Accept": "application/json",
        "User-Agent": "OzonManager/2.0",
    }
    timeout = httpx.Timeout(settings.shipping_quote_timeout_seconds)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        response = await client.post(
            settings.shipping_quote_api_url,
            json=request_body,
            headers=headers,
        )
        response.raise_for_status()
        body = response.json()

    if body.get("code") != 200:
        raise ValueError(str(body.get("msg") or "物流报价接口返回异常"))
    rows = body.get("data", {}).get("rows")
    if not isinstance(rows, list):
        raise ValueError("物流报价接口缺少 rows 数据")

    carriers = normalize_upstream_rows(rows, payload)
    return ShippingQuoteResponse(
        success=True,
        carriers=carriers,
        quote_count=sum(len(carrier.plans) for carrier in carriers),
        fetched_at=datetime.now(timezone.utc),
        cached=False,
        stale=False,
        source_name="卖家国度物流运费",
        source_url=settings.shipping_quote_official_url,
        notice=(
            "OGL 六档费率由本地规则复核：基础价 + 计费重量 × 每公斤价格；"
            "大件按实重与体积重取大，实际以承运商最终结算为准。"
        ),
    )


async def get_shipping_quotes(
    payload: ShippingQuoteRequest,
) -> ShippingQuoteResponse:
    key = _cache_key(payload)
    cached = await _read_cache(key)
    if cached:
        return cached
    try:
        response = await _fetch_upstream(payload)
    except (httpx.HTTPError, ValueError, TypeError) as exc:
        stale = await _read_cache(key, allow_stale=True)
        if stale:
            return stale.model_copy(
                update={
                    "warning": "报价服务暂时不可用，当前显示上次成功获取的缓存报价。",
                }
            )
        raise AppError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="SHIPPING_QUOTE_UNAVAILABLE",
            message="物流报价服务暂时不可用，请稍后重试或前往官方报价页查询",
        ) from exc
    await _write_cache(key, response)
    return response


@router.post(
    "/workbench/shipping-quotes",
    response_model=ShippingQuoteResponse,
)
async def shipping_quotes(
    payload: ShippingQuoteRequest,
    _: UserAccount = Depends(require_user),
) -> ShippingQuoteResponse:
    return await get_shipping_quotes(payload)
