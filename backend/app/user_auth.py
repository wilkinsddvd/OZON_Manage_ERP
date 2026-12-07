from __future__ import annotations

import hashlib
import hmac
import math
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request, Response, status
from jwt import InvalidTokenError
from redis.exceptions import RedisError
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from .config import get_settings
from .database import get_db
from .email_service import EmailDeliveryError, send_verification_email
from .errors import AppError
from .feedback import get_feedback_payload
from .models import EmailVerificationCode, IssueFeedback, PluginClick, UserAccount
from .plugins import PLUGIN_CATALOG, PLUGINS_BY_KEY
from .redis_client import redis_client
from .schemas import (
    EmailCodeRequest,
    EmailCodeResponse,
    EmailCodeVerify,
    FeedbackPayload,
    IssueFeedbackCreate,
    IssueFeedbackRecord,
    UserProfileUpdate,
    UserAuthResponse,
    WorkbenchUser,
)
from .security import (
    USER_TOKEN_TYPE,
    cookie_name,
    create_access_token,
    decode_access_token,
)


router = APIRouter(prefix="/api")
settings = get_settings()
LEGACY_COOKIE = "ozon_user_session"
USER_COOKIE = cookie_name(LEGACY_COOKIE, settings.user_cookie_secure)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else "unknown"


def _hash_ip(value: str) -> str:
    return hmac.new(
        settings.ip_hash_salt.encode(),
        value.encode(),
        hashlib.sha256,
    ).hexdigest()


async def _rate_limit(key: str, limit: int, window: int) -> None:
    try:
        async with redis_client.pipeline(transaction=True) as pipe:
            pipe.incr(key)
            pipe.expire(key, window, nx=True)
            count, _ = await pipe.execute()
    except RedisError as exc:
        raise AppError(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="AUTH_SERVICE_UNAVAILABLE",
            message="认证服务暂时不可用，请稍后重试",
        ) from exc
    if int(count) > limit:
        raise AppError(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            code="AUTH_RATE_LIMITED",
            message="操作过于频繁，请稍后再试",
        )


def _code_hash(email: str, purpose: str, code: str) -> str:
    return hmac.new(
        settings.session_secret.encode(),
        f"{email}:{purpose}:{code}".encode(),
        hashlib.sha256,
    ).hexdigest()


def create_user_session(user: UserAccount) -> str:
    return create_access_token(
        subject=str(user.id),
        token_type=USER_TOKEN_TYPE,
        lifetime_seconds=settings.user_session_seconds,
        audience=settings.jwt_user_audience,
        extra_claims={"email": user.email},
    )


def read_user_session(request: Request) -> tuple[int, str] | None:
    token = request.cookies.get(USER_COOKIE)
    if not token:
        return None
    try:
        data = decode_access_token(
            token,
            expected_type=USER_TOKEN_TYPE,
            audience=settings.jwt_user_audience,
        )
        user_id = int(data["sub"])
        email = _normalize_email(str(data["email"]))
    except (InvalidTokenError, ValueError, KeyError, TypeError):
        return None
    return user_id, email


async def require_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> UserAccount:
    session = read_user_session(request)
    if not session:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="AUTH_REQUIRED",
            message="请先登录",
        )
    user_id, email = session
    user = await db.get(UserAccount, user_id)
    if not user or user.status != "active" or user.email != email:
        raise AppError(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="AUTH_SESSION_EXPIRED",
            message="登录状态已失效，请重新登录",
        )
    return user


@router.post("/auth/email-code", response_model=EmailCodeResponse)
async def request_email_code(
    payload: EmailCodeRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> EmailCodeResponse:
    email = _normalize_email(str(payload.email))
    now = _utcnow()
    latest = (
        await db.execute(
            select(EmailVerificationCode)
            .where(
                EmailVerificationCode.email == email,
                EmailVerificationCode.purpose == payload.purpose,
            )
            .order_by(EmailVerificationCode.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if latest:
        elapsed = (now - latest.created_at).total_seconds()
        if elapsed < 0:
            elapsed = float(settings.email_code_cooldown_seconds)
        if elapsed < settings.email_code_cooldown_seconds:
            retry_after = max(
                1,
                math.ceil(settings.email_code_cooldown_seconds - elapsed),
            )
            raise AppError(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                code="AUTH_CODE_COOLDOWN",
                message=f"请在 {retry_after} 秒后重新获取验证码",
            )

    user = (
        await db.execute(
            select(UserAccount).where(UserAccount.email == email)
        )
    ).scalar_one_or_none()
    if payload.purpose == "register" and user:
        raise AppError(
            status_code=409,
            code="AUTH_EMAIL_ALREADY_REGISTERED",
            message="该邮箱已注册，请直接登录",
        )

    await _rate_limit(
        f"auth-code-ip:{_hash_ip(_client_ip(request))}",
        settings.email_code_ip_hourly_limit,
        60 * 60,
    )
    await _rate_limit(
        f"auth-code-email:{email}",
        settings.email_code_email_hourly_limit,
        60 * 60,
    )

    code = f"{secrets.randbelow(1_000_000):06d}"
    record = EmailVerificationCode(
        email=email,
        purpose=payload.purpose,
        code_hash=_code_hash(email, payload.purpose, code),
        expires_at=now + timedelta(seconds=settings.email_code_ttl_seconds),
        created_at=now,
        request_ip_hash=_hash_ip(_client_ip(request)),
    )
    await db.execute(
        update(EmailVerificationCode)
        .where(
            EmailVerificationCode.email == email,
            EmailVerificationCode.consumed_at.is_(None),
        )
        .values(consumed_at=now)
    )
    db.add(record)
    try:
        await db.commit()
    except SQLAlchemyError as exc:
        await db.rollback()
        raise AppError(
            status_code=503,
            code="AUTH_CODE_SAVE_FAILED",
            message="验证码保存失败",
        ) from exc

    try:
        delivery = await send_verification_email(email, code)
    except EmailDeliveryError as exc:
        record.consumed_at = _utcnow()
        await db.commit()
        raise AppError(
            status_code=503,
            code="AUTH_EMAIL_SEND_FAILED",
            message=str(exc),
        ) from exc

    return EmailCodeResponse(
        success=True,
        message=(
            "验证码已发送，请查收邮箱"
            if delivery == "smtp"
            else "验证码已生成，请在服务端日志中查看"
        ),
        expires_in=settings.email_code_ttl_seconds,
        resend_after=settings.email_code_cooldown_seconds,
        delivery=delivery,
        new_user=user is None,
    )


@router.post("/auth/email-verify", response_model=UserAuthResponse)
async def verify_email_code(
    payload: EmailCodeVerify,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> UserAuthResponse:
    email = _normalize_email(str(payload.email))
    await _rate_limit(
        f"auth-verify-ip:{_hash_ip(_client_ip(request))}",
        30,
        15 * 60,
    )
    record = (
        await db.execute(
            select(EmailVerificationCode)
            .where(
                EmailVerificationCode.email == email,
                EmailVerificationCode.purpose == payload.purpose,
                EmailVerificationCode.consumed_at.is_(None),
            )
            .order_by(EmailVerificationCode.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if not record or record.expires_at < _utcnow():
        raise AppError(
            status_code=400,
            code="AUTH_CODE_EXPIRED",
            message="验证码已失效，请重新获取",
        )
    if record.attempts >= settings.email_code_max_attempts:
        record.consumed_at = _utcnow()
        await db.commit()
        raise AppError(
            status_code=400,
            code="AUTH_CODE_ATTEMPTS_EXCEEDED",
            message="验证码尝试次数过多，请重新获取",
        )

    record.attempts += 1
    expected = _code_hash(email, payload.purpose, payload.code)
    if not hmac.compare_digest(record.code_hash, expected):
        await db.commit()
        raise AppError(
            status_code=400,
            code="AUTH_CODE_INVALID",
            message="验证码不正确",
        )

    user = (
        await db.execute(
            select(UserAccount).where(UserAccount.email == email)
        )
    ).scalar_one_or_none()
    if payload.purpose == "register":
        if not payload.name:
            raise AppError(
                status_code=422,
                code="AUTH_NAME_REQUIRED",
                message="请填写称呼",
            )
        if user:
            raise AppError(
                status_code=409,
                code="AUTH_EMAIL_ALREADY_REGISTERED",
                message="该邮箱已注册，请直接登录",
            )
        user = UserAccount(email=email, name=payload.name)
        db.add(user)
    elif not user:
        local_name = email.split("@", 1)[0].replace(".", " ").replace("_", " ")
        default_name = local_name.strip()[:80] or "Ozon管家用户"
        user = UserAccount(email=email, name=default_name)
        db.add(user)

    record.consumed_at = _utcnow()
    user.last_login_at = _utcnow()
    try:
        await db.commit()
        await db.refresh(user)
    except IntegrityError as exc:
        await db.rollback()
        raise AppError(
            status_code=409,
            code="AUTH_EMAIL_ALREADY_REGISTERED",
            message="该邮箱已注册，请直接登录",
        ) from exc
    except SQLAlchemyError as exc:
        await db.rollback()
        raise AppError(
            status_code=503,
            code="AUTH_LOGIN_FAILED",
            message="登录失败，请稍后重试",
        ) from exc

    response.set_cookie(
        USER_COOKIE,
        create_user_session(user),
        max_age=settings.user_session_seconds,
        httponly=True,
        secure=settings.user_cookie_secure,
        samesite="strict",
        path="/",
    )
    return UserAuthResponse(user=WorkbenchUser.model_validate(user))


@router.get("/auth/me", response_model=UserAuthResponse)
async def user_me(user: UserAccount = Depends(require_user)) -> UserAuthResponse:
    return UserAuthResponse(user=WorkbenchUser.model_validate(user))


@router.patch("/auth/profile", response_model=UserAuthResponse)
async def update_user_profile(
    payload: UserProfileUpdate,
    user: UserAccount = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> UserAuthResponse:
    if payload.name is not None:
        user.name = payload.name
    if payload.complete_onboarding:
        user.onboarding_completed = True
    try:
        await db.commit()
        await db.refresh(user)
    except SQLAlchemyError as exc:
        await db.rollback()
        raise AppError(
            status_code=503,
            code="AUTH_PROFILE_UPDATE_FAILED",
            message="昵称保存失败，请稍后重试",
        ) from exc
    return UserAuthResponse(user=WorkbenchUser.model_validate(user))


@router.delete("/auth/logout")
async def user_logout(response: Response) -> dict:
    for name in {USER_COOKIE, LEGACY_COOKIE}:
        response.delete_cookie(
            name,
            path="/",
            secure=settings.user_cookie_secure,
            httponly=True,
            samesite="strict",
        )
    return {"success": True}


@router.get("/workbench/overview")
async def workbench_overview(
    user: UserAccount = Depends(require_user),
) -> dict:
    modules = [
        {
            "key": "commission",
            "title": "平台佣金",
            "category": "经营工具",
            "description": "检索 Ozon 类目佣金档位并应用到定价和利润计算。",
            "status": "available",
        },
        {
            "key": "stores",
            "title": "店铺信息",
            "category": "店铺数据",
            "description": "接入并搜索 Ozon 店铺，刷新商品数量与同步状态。",
            "status": "available",
        },
        {
            "key": "plugins",
            "title": "工具中心",
            "category": "工具",
            "description": "通过官方外链使用 AI、翻译、浏览器、物流和商品数据工具。",
            "status": "available",
        },
    ]
    return {
        "user": WorkbenchUser.model_validate(user).model_dump(mode="json"),
        "modules": modules,
        "plugins": PLUGIN_CATALOG,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/workbench/feedback", response_model=FeedbackPayload)
async def workbench_feedback(
    _: UserAccount = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> FeedbackPayload:
    return await get_feedback_payload(db, enabled_only=True)


@router.get(
    "/workbench/issue-feedback",
    response_model=list[IssueFeedbackRecord],
)
async def list_issue_feedback(
    user: UserAccount = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> list[IssueFeedbackRecord]:
    items = (
        await db.execute(
            select(IssueFeedback)
            .where(IssueFeedback.user_id == user.id)
            .order_by(IssueFeedback.created_at.desc())
            .limit(20)
        )
    ).scalars().all()
    return [IssueFeedbackRecord.model_validate(item) for item in items]


@router.post(
    "/workbench/issue-feedback",
    response_model=IssueFeedbackRecord,
    status_code=status.HTTP_201_CREATED,
)
async def create_issue_feedback(
    payload: IssueFeedbackCreate,
    user: UserAccount = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> IssueFeedbackRecord:
    await _rate_limit(f"issue-feedback-user:{user.id}", 10, 24 * 60 * 60)
    item = IssueFeedback(
        user_id=user.id,
        user_email=user.email,
        category=payload.category,
        subject=payload.subject,
        description=payload.description,
        contact=payload.contact or user.email,
    )
    db.add(item)
    try:
        await db.commit()
        await db.refresh(item)
    except SQLAlchemyError as exc:
        await db.rollback()
        raise AppError(
            status_code=503,
            code="ISSUE_FEEDBACK_CREATE_FAILED",
            message="问题反馈提交失败，请稍后重试",
        ) from exc
    return IssueFeedbackRecord.model_validate(item)


@router.get("/plugins")
async def list_plugins(
    _: UserAccount = Depends(require_user),
) -> dict:
    return {"items": PLUGIN_CATALOG}


@router.post("/plugins/{plugin_key}/click")
async def record_plugin_click(
    plugin_key: str,
    request: Request,
    user: UserAccount = Depends(require_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    plugin = PLUGINS_BY_KEY.get(plugin_key)
    if not plugin:
        raise AppError(
            status_code=404,
            code="PLUGIN_NOT_FOUND",
            message="插件不存在",
        )
    db.add(
        PluginClick(
            user_id=user.id,
            plugin_key=plugin_key,
            target_url=str(plugin["url"]),
            request_ip_hash=_hash_ip(_client_ip(request)),
        )
    )
    try:
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
    return {"success": True, "url": plugin["url"]}
