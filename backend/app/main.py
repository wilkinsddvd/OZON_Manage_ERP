from __future__ import annotations

import asyncio
import base64
import csv
import hashlib
import hmac
import io
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime, time as day_time, timedelta, timezone
from urllib.parse import urlsplit

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from jwt import InvalidTokenError
from redis.exceptions import RedisError
from sqlalchemy import func, or_, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from .config import get_settings
from .baidu_conversion import EVENT_TYPES, report_baidu_conversion
from .content_hry import get_site_content as get_hry_content
from .content_ozon import get_site_content as get_ozon_content
from .database import engine, get_db, init_database
from .errors import (
    AppError,
    STATUS_ERROR_CODES,
    error_body,
    validation_message,
)
from .feedback import ensure_feedback_seeded, get_feedback_payload
from .exchange_rates import router as exchange_rate_router
from .models import (
    BaiduConversion,
    IssueFeedback,
    Lead,
    WorkbenchFeedbackItem,
    WorkbenchFeedbackSetting,
)
from .ozon_stores import router as ozon_stores_router
from .redis_client import redis_client
from .schemas import (
    AdminCredentials,
    AdminUser,
    BaiduConversionRecord,
    CountItem,
    DashboardStats,
    FeedbackItemCreate,
    FeedbackItemRecord,
    FeedbackItemUpdate,
    FeedbackPayload,
    FeedbackSettingsUpdate,
    IssueFeedbackRecord,
    IssueFeedbackUpdate,
    LeadCreate,
    LeadListResponse,
    LeadRecord,
    LeadResponse,
    LeadUpdate,
)
from .shipping_quotes import router as shipping_quotes_router
from .security import (
    ADMIN_TOKEN_TYPE,
    cookie_name,
    create_access_token,
    decode_access_token,
)
from .user_auth import router as user_auth_router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("ozon_manager.api")
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        await init_database()
        logger.info("Database schema ready")
    except Exception as exc:
        logger.warning("Database initialization failed: %s", exc)
    yield
    await engine.dispose()
    await redis_client.aclose()


app = FastAPI(
    title=settings.app_name,
    version="2.0.0",
    lifespan=lifespan,
)


def _request_id(request: Request) -> str:
    value = getattr(request.state, "request_id", "")
    if value:
        return str(value)
    header = request.headers.get("x-request-id", "").strip()
    return header[:64] or uuid.uuid4().hex[:12]


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id", "").strip()
    if not request_id:
        request_id = uuid.uuid4().hex[:12]
    request.state.request_id = request_id[:64]
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.middleware("http")
async def security_guard(request: Request, call_next):
    if not getattr(request.state, "request_id", ""):
        request.state.request_id = (
            request.headers.get("x-request-id", "").strip()[:64]
            or uuid.uuid4().hex[:12]
        )
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        fetch_site = request.headers.get("sec-fetch-site", "").lower()
        origin = request.headers.get("origin", "").strip()
        referer = request.headers.get("referer", "").strip()
        request_origin = origin
        if not request_origin and referer:
            parsed_referer = urlsplit(referer)
            request_origin = (
                f"{parsed_referer.scheme}://{parsed_referer.netloc}"
                if parsed_referer.scheme and parsed_referer.netloc
                else ""
            )
        origin_rejected = fetch_site == "cross-site" or (
            bool(request_origin)
            and request_origin not in set(settings.cors_origin_list)
        )
        if origin_rejected:
            request_id = _request_id(request)
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content=error_body(
                    code="CSRF_ORIGIN_REJECTED",
                    message="请求来源校验失败，请刷新页面后重试",
                    request_id=request_id,
                    status_code=403,
                ),
                headers={
                    "X-Request-ID": request_id,
                    "Cache-Control": "no-store",
                },
            )

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Permissions-Policy",
        "camera=(), microphone=(), geolocation=()",
    )
    if request.url.path.startswith(
        (
            f"{settings.api_prefix}/auth",
            f"{settings.api_prefix}/workbench",
            f"{settings.api_prefix}/admin",
        )
    ):
        response.headers["Cache-Control"] = "no-store"
        response.headers.setdefault("Pragma", "no-cache")
    return response


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    request_id = _request_id(request)
    return JSONResponse(
        status_code=exc.status_code,
        content=error_body(
            code=exc.code,
            message=exc.message,
            request_id=request_id,
            status_code=exc.status_code,
            fields=exc.fields,
        ),
        headers={**(exc.headers or {}), "X-Request-ID": request_id},
    )


@app.exception_handler(HTTPException)
async def http_error_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    request_id = _request_id(request)
    message = (
        exc.detail
        if isinstance(exc.detail, str)
        else "请求处理失败，请稍后重试"
    )
    code = getattr(exc, "code", None) or STATUS_ERROR_CODES.get(
        exc.status_code,
        f"HTTP_{exc.status_code}",
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=error_body(
            code=code,
            message=message,
            request_id=request_id,
            status_code=exc.status_code,
        ),
        headers={**(exc.headers or {}), "X-Request-ID": request_id},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    request_id = _request_id(request)
    fields = [
        {
            "field": ".".join(str(part) for part in error.get("loc", [])[1:]),
            "message": validation_message(error),
            "type": error.get("type", "validation_error"),
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content=error_body(
            code="VALIDATION_ERROR",
            message=fields[0]["message"] if fields else "请求参数校验失败",
            request_id=request_id,
            status_code=422,
            fields=fields,
        ),
        headers={"X-Request-ID": request_id},
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    request_id = _request_id(request)
    logger.exception(
        "Unhandled request error request_id=%s path=%s",
        request_id,
        request.url.path,
    )
    return JSONResponse(
        status_code=500,
        content=error_body(
            code="INTERNAL_ERROR",
            message="服务处理失败，请稍后重试",
            request_id=request_id,
            status_code=500,
        ),
        headers={"X-Request-ID": request_id},
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)
app.include_router(user_auth_router)
app.include_router(ozon_stores_router)
app.include_router(shipping_quotes_router)
app.include_router(exchange_rate_router)

LEGACY_ADMIN_COOKIE = "ozon_admin_session"
ADMIN_COOKIE = cookie_name(LEGACY_ADMIN_COOKIE, settings.admin_cookie_secure)
ADMIN_SESSION_SECONDS = 8 * 60 * 60


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else "unknown"


def hash_ip(ip_address: str) -> str:
    return hmac.new(
        settings.ip_hash_salt.encode(),
        ip_address.encode(),
        hashlib.sha256,
    ).hexdigest()


async def increment_rate_key(key: str, limit: int, window: int) -> None:
    try:
        async with redis_client.pipeline(transaction=True) as pipe:
            pipe.incr(key)
            pipe.expire(key, window, nx=True)
            count, _ = await pipe.execute()
    except RedisError as exc:
        logger.exception("Redis unavailable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="服务暂时不可用，请稍后重试",
        ) from exc
    if int(count) > limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="操作过于频繁，请稍后再试",
        )


async def enforce_lead_rate_limit(request: Request, site: str) -> str:
    ip_hash = hash_ip(client_ip(request))
    await increment_rate_key(
        f"lead-rate:{site}:{ip_hash}",
        settings.lead_rate_limit,
        settings.lead_rate_window_seconds,
    )
    return ip_hash


def create_admin_session(username: str) -> str:
    return create_access_token(
        subject=username,
        token_type=ADMIN_TOKEN_TYPE,
        lifetime_seconds=ADMIN_SESSION_SECONDS,
        audience=settings.jwt_admin_audience,
    )


def _decode_base64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def verify_admin_password(password: str) -> bool:
    stored_hash = settings.admin_password_hash.strip()
    if not stored_hash:
        return hmac.compare_digest(password, settings.admin_password)
    try:
        scheme, iterations_text, salt_text, digest_text = stored_hash.split(":", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iterations_text)
        expected = _decode_base64(digest_text)
        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            _decode_base64(salt_text),
            iterations,
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def read_admin_session(request: Request) -> str | None:
    token = request.cookies.get(ADMIN_COOKIE)
    if not token:
        return None
    try:
        data = decode_access_token(
            token,
            expected_type=ADMIN_TOKEN_TYPE,
            audience=settings.jwt_admin_audience,
        )
        username = str(data["sub"])
    except (InvalidTokenError, ValueError, KeyError, TypeError):
        return None
    if not hmac.compare_digest(username, settings.admin_username):
        return None
    return username


async def require_admin(request: Request) -> AdminUser:
    username = read_admin_session(request)
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="请先登录",
        )
    return AdminUser(username=str(username))


def normalize_site(site: str | None) -> str | None:
    if not site or site == "all":
        return None
    if site not in {"hry", "ozon"}:
        raise HTTPException(status_code=422, detail="站点参数无效")
    return site


def lead_filters(
    site: str | None,
    lead_status: str | None,
    keyword: str | None,
    q: str | None,
    date_from: date | None,
    date_to: date | None,
) -> list:
    conditions = []
    normalized_site = normalize_site(site)
    if normalized_site:
        conditions.append(Lead.site == normalized_site)
    if lead_status and lead_status != "all":
        conditions.append(Lead.status == lead_status)
    if keyword:
        conditions.append(Lead.keyword.like(f"%{keyword.strip()}%"))
    if q:
        term = f"%{q.strip()}%"
        conditions.append(
            or_(
                Lead.name.like(term),
                Lead.company.like(term),
                Lead.phone.like(term),
                Lead.email.like(term),
                Lead.keyword.like(term),
            )
        )
    if date_from:
        conditions.append(
            Lead.created_at >= datetime.combine(date_from, day_time.min)
        )
    if date_to:
        conditions.append(
            Lead.created_at < datetime.combine(
                date_to + timedelta(days=1), day_time.min
            )
        )
    return conditions


@app.post(f"{settings.api_prefix}/admin/login", response_model=AdminUser)
async def admin_login(
    payload: AdminCredentials,
    request: Request,
    response: Response,
) -> AdminUser:
    ip_hash = hash_ip(client_ip(request))
    await increment_rate_key(
        f"admin-login:{ip_hash}",
        settings.login_rate_limit,
        settings.login_rate_window_seconds,
    )
    username_ok = hmac.compare_digest(payload.username, settings.admin_username)
    password_ok = verify_admin_password(payload.password)
    if not username_ok or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )
    response.set_cookie(
        ADMIN_COOKIE,
        create_admin_session(settings.admin_username),
        max_age=ADMIN_SESSION_SECONDS,
        httponly=True,
        secure=settings.admin_cookie_secure,
        samesite="strict",
        path="/",
    )
    return AdminUser(username=settings.admin_username)


@app.get(f"{settings.api_prefix}/admin/me", response_model=AdminUser)
async def admin_me(admin: AdminUser = Depends(require_admin)) -> AdminUser:
    return admin


@app.delete(f"{settings.api_prefix}/admin/logout")
async def admin_logout(response: Response) -> dict:
    for name in {ADMIN_COOKIE, LEGACY_ADMIN_COOKIE}:
        response.delete_cookie(
            name,
            path="/",
            secure=settings.admin_cookie_secure,
            httponly=True,
            samesite="strict",
        )
    return {"success": True}


@app.get(
    f"{settings.api_prefix}/admin/feedback",
    response_model=FeedbackPayload,
)
async def admin_feedback(
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> FeedbackPayload:
    return await get_feedback_payload(db, enabled_only=False)


@app.post(
    f"{settings.api_prefix}/admin/feedback",
    response_model=FeedbackItemRecord,
    status_code=status.HTTP_201_CREATED,
)
async def create_feedback_item(
    payload: FeedbackItemCreate,
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> FeedbackItemRecord:
    await ensure_feedback_seeded(db)
    item = WorkbenchFeedbackItem(**payload.model_dump())
    db.add(item)
    try:
        await db.commit()
        await db.refresh(item)
    except SQLAlchemyError as exc:
        await db.rollback()
        raise HTTPException(status_code=503, detail="反馈内容保存失败") from exc
    return FeedbackItemRecord.model_validate(item)


@app.patch(
    f"{settings.api_prefix}/admin/feedback/settings",
    response_model=FeedbackPayload,
)
async def update_feedback_settings(
    payload: FeedbackSettingsUpdate,
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> FeedbackPayload:
    await ensure_feedback_seeded(db)
    record = await db.get(WorkbenchFeedbackSetting, 1)
    if not record:
        raise HTTPException(status_code=404, detail="反馈设置不存在")
    record.display_count = payload.display_count
    record.playback_seconds = payload.playback_seconds
    try:
        await db.commit()
    except SQLAlchemyError as exc:
        await db.rollback()
        raise HTTPException(status_code=503, detail="反馈设置保存失败") from exc
    return await get_feedback_payload(db, enabled_only=False)


@app.patch(
    f"{settings.api_prefix}/admin/feedback/{{item_id}}",
    response_model=FeedbackItemRecord,
)
async def update_feedback_item(
    item_id: int,
    payload: FeedbackItemUpdate,
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> FeedbackItemRecord:
    item = await db.get(WorkbenchFeedbackItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="反馈内容不存在")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    try:
        await db.commit()
        await db.refresh(item)
    except SQLAlchemyError as exc:
        await db.rollback()
        raise HTTPException(status_code=503, detail="反馈内容保存失败") from exc
    return FeedbackItemRecord.model_validate(item)


@app.delete(f"{settings.api_prefix}/admin/feedback/{{item_id}}")
async def delete_feedback_item(
    item_id: int,
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    item = await db.get(WorkbenchFeedbackItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="反馈内容不存在")
    await db.delete(item)
    try:
        await db.commit()
    except SQLAlchemyError as exc:
        await db.rollback()
        raise HTTPException(status_code=503, detail="反馈内容删除失败") from exc
    return {"success": True}


@app.get(
    f"{settings.api_prefix}/admin/issue-feedback",
    response_model=list[IssueFeedbackRecord],
)
async def list_admin_issue_feedback(
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> list[IssueFeedbackRecord]:
    items = (
        await db.execute(
            select(IssueFeedback)
            .order_by(IssueFeedback.created_at.desc())
            .limit(500)
        )
    ).scalars().all()
    return [IssueFeedbackRecord.model_validate(item) for item in items]


@app.patch(
    f"{settings.api_prefix}/admin/issue-feedback/{{feedback_id}}",
    response_model=IssueFeedbackRecord,
)
async def update_admin_issue_feedback(
    feedback_id: int,
    payload: IssueFeedbackUpdate,
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> IssueFeedbackRecord:
    item = await db.get(IssueFeedback, feedback_id)
    if not item:
        raise HTTPException(status_code=404, detail="问题反馈不存在")
    item.status = payload.status
    item.admin_notes = payload.admin_notes
    try:
        await db.commit()
        await db.refresh(item)
    except SQLAlchemyError as exc:
        await db.rollback()
        raise HTTPException(status_code=503, detail="问题反馈更新失败") from exc
    return IssueFeedbackRecord.model_validate(item)


@app.get(f"{settings.api_prefix}/site")
async def site_content(
    site: str = Query(default="hry"),
    landing: str | None = Query(default=None, max_length=80),
    kw: str | None = Query(default=None, max_length=200),
    keyword: str | None = Query(default=None, max_length=200),
    bd_keyword: str | None = Query(default=None, max_length=200),
    utm_term: str | None = Query(default=None, max_length=200),
) -> dict:
    site_key = normalize_site(site)
    if not site_key:
        raise HTTPException(status_code=422, detail="必须指定站点")
    effective_keyword = keyword or kw or bd_keyword or utm_term
    if site_key == "ozon":
        return get_ozon_content(landing=landing, keyword=effective_keyword)
    return get_hry_content(landing=landing, keyword=effective_keyword)


@app.get(f"{settings.api_prefix}/health")
async def health(
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> dict:
    database_ok = False
    redis_ok = False
    try:
        await asyncio.wait_for(db.execute(text("SELECT 1")), timeout=2)
        database_ok = True
    except Exception as exc:
        logger.warning("Database health check failed: %s", exc)
    try:
        redis_ok = bool(await asyncio.wait_for(redis_client.ping(), timeout=2))
    except Exception as exc:
        logger.warning("Redis health check failed: %s", exc)

    healthy = database_ok and redis_ok
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "status": "ok" if healthy else "degraded",
        "mysql": database_ok,
        "redis": redis_ok,
        "environment": settings.environment,
    }


@app.post(
    f"{settings.api_prefix}/leads",
    response_model=LeadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_lead(
    payload: LeadCreate,
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> LeadResponse:
    ip_hash = await enforce_lead_rate_limit(request, payload.site)
    lead = Lead(
        site=payload.site,
        name=payload.name,
        company=payload.company,
        phone=payload.phone,
        email=str(payload.email) if payload.email else None,
        market=payload.market,
        message=payload.message,
        source=payload.source,
        landing_page=payload.landing_page,
        landing_url=payload.landing_url,
        keyword=payload.keyword,
        bd_vid=payload.bd_vid,
        utm_source=payload.utm_source,
        utm_campaign=payload.utm_campaign,
        utm_term=payload.utm_term,
        referrer=payload.referrer,
        consent_version=settings.privacy_policy_version,
        consented_at=datetime.now(timezone.utc).replace(tzinfo=None),
        privacy_policy_url=settings.privacy_policy_url,
        ip_hash=ip_hash,
    )
    db.add(lead)
    try:
        await db.commit()
        await db.refresh(lead)
    except SQLAlchemyError as exc:
        await db.rollback()
        logger.warning("Lead persistence failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="数据库暂未就绪，请检查 MySQL 配置后重试",
        ) from exc
    background_tasks.add_task(report_baidu_conversion, lead.id, "form")
    return LeadResponse(
        success=True,
        message="需求已收到，我们会尽快与你联系。",
        lead_id=lead.id,
    )


@app.get(
    f"{settings.api_prefix}/admin/stats",
    response_model=DashboardStats,
)
async def dashboard_stats(
    site: str = Query(default="all"),
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> DashboardStats:
    site_key = normalize_site(site)
    conditions = [Lead.site == site_key] if site_key else []
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    today_start = datetime.combine(now.date(), day_time.min)

    async def count_where(*extra) -> int:
        value = await db.scalar(
            select(func.count(Lead.id)).where(*conditions, *extra)
        )
        return int(value or 0)

    site_rows = (
        await db.execute(
            select(Lead.site, func.count(Lead.id))
            .where(*conditions)
            .group_by(Lead.site)
            .order_by(Lead.site)
        )
    ).all()
    status_rows = (
        await db.execute(
            select(Lead.status, func.count(Lead.id))
            .where(*conditions)
            .group_by(Lead.status)
            .order_by(Lead.status)
        )
    ).all()
    keyword_rows = (
        await db.execute(
            select(Lead.keyword, func.count(Lead.id))
            .where(*conditions, Lead.keyword.is_not(None), Lead.keyword != "")
            .group_by(Lead.keyword)
            .order_by(func.count(Lead.id).desc())
            .limit(8)
        )
    ).all()

    return DashboardStats(
        total=await count_where(),
        today=await count_where(Lead.created_at >= today_start),
        last_7_days=await count_where(
            Lead.created_at >= now - timedelta(days=7)
        ),
        last_30_days=await count_where(
            Lead.created_at >= now - timedelta(days=30)
        ),
        sites=[CountItem(label=str(key), count=int(value)) for key, value in site_rows],
        statuses=[
            CountItem(label=str(key), count=int(value))
            for key, value in status_rows
        ],
        top_keywords=[
            CountItem(label=str(key), count=int(value))
            for key, value in keyword_rows
        ],
    )


@app.get(
    f"{settings.api_prefix}/admin/leads",
    response_model=LeadListResponse,
)
async def list_leads(
    site: str = Query(default="all"),
    lead_status: str | None = Query(default=None, alias="status"),
    keyword: str | None = Query(default=None, max_length=200),
    q: str | None = Query(default=None, max_length=200),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> LeadListResponse:
    conditions = lead_filters(site, lead_status, keyword, q, date_from, date_to)
    total = int(
        await db.scalar(
            select(func.count(Lead.id)).where(*conditions)
        )
        or 0
    )
    rows = (
        await db.execute(
            select(Lead)
            .where(*conditions)
            .order_by(Lead.created_at.desc(), Lead.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return LeadListResponse(
        items=[LeadRecord.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@app.get(f"{settings.api_prefix}/admin/leads/export.csv")
async def export_leads(
    site: str = Query(default="all"),
    lead_status: str | None = Query(default=None, alias="status"),
    keyword: str | None = Query(default=None, max_length=200),
    q: str | None = Query(default=None, max_length=200),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Response:
    conditions = lead_filters(site, lead_status, keyword, q, date_from, date_to)
    rows = (
        await db.execute(
            select(Lead)
            .where(*conditions)
            .order_by(Lead.created_at.desc(), Lead.id.desc())
        )
    ).scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "ID",
            "站点",
            "提交时间",
            "姓名",
            "公司",
            "电话",
            "邮箱",
            "市场",
            "需求",
            "状态",
            "负责人",
            "关键词",
            "落地页",
            "bd_vid",
            "UTM Source",
            "UTM Campaign",
            "UTM Term",
            "备注",
        ]
    )
    for lead in rows:
        writer.writerow(
            [
                lead.id,
                lead.site,
                lead.created_at.isoformat() if lead.created_at else "",
                lead.name,
                lead.company,
                lead.phone,
                lead.email or "",
                lead.market,
                lead.message or "",
                lead.status,
                lead.assigned_to or "",
                lead.keyword or "",
                lead.landing_page or "",
                lead.bd_vid or "",
                lead.utm_source or "",
                lead.utm_campaign or "",
                lead.utm_term or "",
                lead.notes or "",
            ]
        )
    filename = f"leads-{datetime.now().strftime('%Y%m%d-%H%M')}.csv"
    return Response(
        content=output.getvalue().encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.patch(
    f"{settings.api_prefix}/admin/leads/{{lead_id}}",
    response_model=LeadRecord,
)
async def update_lead(
    lead_id: int,
    payload: LeadUpdate,
    background_tasks: BackgroundTasks,
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> LeadRecord:
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="线索不存在")

    previous_status = lead.status
    updates = payload.model_dump(exclude_unset=True)
    if "status" in updates and updates["status"] == "contacted" and not lead.contacted_at:
        updates["contacted_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    for field, value in updates.items():
        setattr(lead, field, value)
    try:
        await db.commit()
        await db.refresh(lead)
    except SQLAlchemyError as exc:
        await db.rollback()
        raise HTTPException(status_code=503, detail="保存失败，请稍后重试") from exc
    if lead.status != previous_status:
        if lead.status in {"qualified", "won"}:
            background_tasks.add_task(
                report_baidu_conversion,
                lead.id,
                "qualified",
            )
        if lead.status == "won":
            background_tasks.add_task(
                report_baidu_conversion,
                lead.id,
                "deal",
            )
    return LeadRecord.model_validate(lead)


@app.delete(f"{settings.api_prefix}/admin/leads/{{lead_id}}")
async def delete_or_anonymize_lead(
    lead_id: int,
    mode: str = Query(default="anonymize", pattern="^(anonymize|delete)$"),
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="线索不存在")

    if mode == "delete":
        await db.delete(lead)
        await db.commit()
        return {"success": True, "mode": "delete"}

    now = datetime.now(timezone.utc).replace(tzinfo=None)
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
    conversion_events = (
        await db.execute(
            select(BaiduConversion).where(BaiduConversion.lead_id == lead_id)
        )
    ).scalars().all()
    for event in conversion_events:
        event.logid_url = "[redacted]"
    await db.commit()
    return {"success": True, "mode": "anonymize"}


@app.get(
    f"{settings.api_prefix}/admin/leads/{{lead_id}}/conversions",
    response_model=list[BaiduConversionRecord],
)
async def list_lead_conversions(
    lead_id: int,
    _: AdminUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> list[BaiduConversionRecord]:
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="线索不存在")
    events = (
        await db.execute(
            select(BaiduConversion)
            .where(BaiduConversion.lead_id == lead_id)
            .order_by(BaiduConversion.created_at.asc())
        )
    ).scalars().all()
    return [
        BaiduConversionRecord.model_validate(event) for event in events
    ]


@app.post(
    f"{settings.api_prefix}/admin/leads/{{lead_id}}/conversions/{{event_type}}/retry"
)
async def retry_lead_conversion(
    lead_id: int,
    event_type: str,
    background_tasks: BackgroundTasks,
    _: AdminUser = Depends(require_admin),
) -> dict:
    if event_type not in EVENT_TYPES:
        raise HTTPException(status_code=422, detail="不支持的转化事件")
    background_tasks.add_task(
        report_baidu_conversion,
        lead_id,
        event_type,
        force=True,
    )
    return {"success": True, "message": "已加入回传队列"}
