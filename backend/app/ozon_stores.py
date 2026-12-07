from __future__ import annotations

import base64
import hashlib
from datetime import datetime, timezone
from typing import Any

import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from .config import get_settings
from .database import get_db
from .errors import AppError
from .models import OzonStoreConnection, UserAccount
from .schemas import (
    OzonStoreConnectRequest,
    OzonStoreListResponse,
    OzonStoreRecord,
)
from .user_auth import require_user


router = APIRouter(prefix="/api")
settings = get_settings()

MAX_STORES_PER_USER = 20


class OzonStoreAuthError(RuntimeError):
    pass


class OzonStoreApiError(RuntimeError):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _fernet() -> Fernet:
    digest = hashlib.sha256(settings.session_secret.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_api_key(api_key: str) -> str:
    return _fernet().encrypt(api_key.encode()).decode()


def decrypt_api_key(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except (InvalidToken, ValueError) as exc:
        raise OzonStoreAuthError("店铺密钥无法解密，请重新接入店铺") from exc


async def fetch_product_count(client_id: str, api_key: str) -> int:
    headers = {
        "Client-Id": client_id,
        "Api-Key": api_key,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "OzonManager/2.0",
    }
    timeout = httpx.Timeout(settings.ozon_store_api_timeout_seconds)
    url = f"{settings.ozon_seller_api_url.rstrip('/')}/v3/product/list"
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        response = await client.post(
            url,
            headers=headers,
            json={
                "filter": {"visibility": "ALL"},
                "last_id": "",
                "limit": 1,
            },
        )
    if response.status_code in {401, 403}:
        raise OzonStoreAuthError("Client-Id 或 Api-Key 无效")
    if response.status_code == 429:
        raise OzonStoreApiError("Ozon 接口请求频率过高")
    try:
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise OzonStoreApiError("Ozon Seller API 返回异常") from exc

    result = payload.get("result")
    if not isinstance(result, dict):
        raise OzonStoreApiError("Ozon Seller API 缺少商品数据")
    total = result.get("total")
    if total is None:
        items = result.get("items")
        total = len(items) if isinstance(items, list) else None
    try:
        return max(0, int(total))
    except (TypeError, ValueError) as exc:
        raise OzonStoreApiError("Ozon Seller API 商品数量格式异常") from exc


def _to_record(store: OzonStoreConnection) -> OzonStoreRecord:
    return OzonStoreRecord.model_validate(store)


def _store_error(error: Exception) -> AppError:
    if isinstance(error, OzonStoreAuthError):
        return AppError(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="OZON_STORE_AUTH_FAILED",
            message=str(error),
        )
    if isinstance(error, httpx.HTTPError):
        return AppError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="OZON_STORE_API_UNAVAILABLE",
            message="暂时无法连接 Ozon Seller API，请稍后重试",
        )
    return AppError(
        status_code=status.HTTP_502_BAD_GATEWAY,
        code="OZON_STORE_API_ERROR",
        message=str(error) or "Ozon Seller API 返回异常",
    )


async def _owned_store(
    db: AsyncSession,
    user_id: int,
    store_id: int,
) -> OzonStoreConnection:
    store = (
        await db.execute(
            select(OzonStoreConnection).where(
                OzonStoreConnection.id == store_id,
                OzonStoreConnection.user_id == user_id,
            )
        )
    ).scalar_one_or_none()
    if not store:
        raise AppError(
            status_code=status.HTTP_404_NOT_FOUND,
            code="OZON_STORE_NOT_FOUND",
            message="店铺不存在",
        )
    return store


@router.get("/ozon/stores", response_model=OzonStoreListResponse)
async def list_ozon_stores(
    q: str = Query(default="", max_length=160),
    user: UserAccount = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> OzonStoreListResponse:
    query = q.strip()
    statement = select(OzonStoreConnection).where(
        OzonStoreConnection.user_id == user.id
    )
    if query:
        pattern = f"%{query}%"
        statement = statement.where(
            or_(
                OzonStoreConnection.name.ilike(pattern),
                OzonStoreConnection.client_id.ilike(pattern),
            )
        )
    stores = (
        await db.execute(
            statement.order_by(OzonStoreConnection.created_at.desc())
        )
    ).scalars().all()
    return OzonStoreListResponse(
        items=[_to_record(store) for store in stores],
        total=len(stores),
        query=query,
    )


@router.post(
    "/ozon/stores",
    response_model=OzonStoreRecord,
    status_code=status.HTTP_201_CREATED,
)
async def connect_ozon_store(
    payload: OzonStoreConnectRequest,
    user: UserAccount = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> OzonStoreRecord:
    existing = (
        await db.execute(
            select(OzonStoreConnection).where(
                OzonStoreConnection.user_id == user.id,
                OzonStoreConnection.client_id == payload.client_id,
            )
        )
    ).scalar_one_or_none()
    if not existing:
        store_count = await db.scalar(
            select(func.count())
            .select_from(OzonStoreConnection)
            .where(OzonStoreConnection.user_id == user.id)
        )
        if int(store_count or 0) >= MAX_STORES_PER_USER:
            raise AppError(
                status_code=status.HTTP_409_CONFLICT,
                code="OZON_STORE_LIMIT_REACHED",
                message=f"每个账号最多接入 {MAX_STORES_PER_USER} 个店铺",
            )

    try:
        product_count = await fetch_product_count(
            payload.client_id,
            payload.api_key,
        )
    except (OzonStoreAuthError, OzonStoreApiError, httpx.HTTPError) as exc:
        raise _store_error(exc) from exc

    now = _utcnow()
    store = existing or OzonStoreConnection(
        user_id=user.id,
        client_id=payload.client_id,
        api_key_ciphertext="",
    )
    store.name = payload.name
    store.api_key_ciphertext = encrypt_api_key(payload.api_key)
    store.status = "active"
    store.product_count = product_count
    store.last_synced_at = now
    store.last_error = None
    if not existing:
        db.add(store)
    try:
        await db.commit()
        await db.refresh(store)
    except IntegrityError as exc:
        await db.rollback()
        raise AppError(
            status_code=status.HTTP_409_CONFLICT,
            code="OZON_STORE_ALREADY_EXISTS",
            message="该店铺已经接入",
        ) from exc
    except SQLAlchemyError as exc:
        await db.rollback()
        raise AppError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="OZON_STORE_SAVE_FAILED",
            message="店铺信息保存失败",
        ) from exc
    return _to_record(store)


@router.post(
    "/ozon/stores/{store_id}/refresh",
    response_model=OzonStoreRecord,
)
async def refresh_ozon_store(
    store_id: int,
    user: UserAccount = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> OzonStoreRecord:
    store = await _owned_store(db, user.id, store_id)
    try:
        product_count = await fetch_product_count(
            store.client_id,
            decrypt_api_key(store.api_key_ciphertext),
        )
    except (OzonStoreAuthError, OzonStoreApiError, httpx.HTTPError) as exc:
        store.status = "error"
        store.last_error = str(exc)
        await db.commit()
        raise _store_error(exc) from exc

    store.status = "active"
    store.product_count = product_count
    store.last_synced_at = _utcnow()
    store.last_error = None
    await db.commit()
    await db.refresh(store)
    return _to_record(store)
