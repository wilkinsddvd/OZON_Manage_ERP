from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


SiteKey = Literal["hry", "ozon"]
LeadStatus = Literal["new", "contacted", "qualified", "won", "lost"]


class LeadCreate(BaseModel):
    site: SiteKey = "hry"
    name: str = Field(min_length=2, max_length=80)
    company: str = Field(min_length=2, max_length=160)
    phone: str = Field(min_length=6, max_length=40)
    email: EmailStr | None = None
    market: str = Field(min_length=2, max_length=80)
    message: str | None = Field(default=None, max_length=1200)
    consent: bool
    source: str = Field(default="website", max_length=120)
    landing_page: str | None = Field(default=None, max_length=200)
    landing_url: str | None = Field(default=None, max_length=1024)
    keyword: str | None = Field(default=None, max_length=200)
    bd_vid: str | None = Field(default=None, max_length=200)
    utm_source: str | None = Field(default=None, max_length=200)
    utm_campaign: str | None = Field(default=None, max_length=200)
    utm_term: str | None = Field(default=None, max_length=200)
    referrer: str | None = Field(default=None, max_length=500)
    consent_version: str | None = Field(default="2026-12", max_length=40)

    @field_validator(
        "name",
        "company",
        "phone",
        "market",
        "message",
        "source",
        "landing_page",
        "landing_url",
        "keyword",
        "bd_vid",
        "utm_source",
        "utm_campaign",
        "utm_term",
        "referrer",
        "consent_version",
    )
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value

    @field_validator("consent")
    @classmethod
    def require_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError("请先同意隐私与联系说明")
        return value


class LeadResponse(BaseModel):
    success: bool
    message: str
    lead_id: int


class LeadRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    site: SiteKey
    name: str
    company: str
    phone: str
    email: str | None
    market: str
    message: str | None
    source: str
    status: LeadStatus
    landing_page: str | None
    landing_url: str | None
    keyword: str | None
    bd_vid: str | None
    utm_source: str | None
    utm_campaign: str | None
    utm_term: str | None
    referrer: str | None
    assigned_to: str | None
    notes: str | None
    next_follow_up_at: datetime | None
    contacted_at: datetime | None
    consent_version: str | None
    consented_at: datetime | None
    privacy_policy_url: str | None
    anonymized_at: datetime | None
    created_at: datetime
    updated_at: datetime | None


class LeadListResponse(BaseModel):
    items: list[LeadRecord]
    total: int
    page: int
    page_size: int


class LeadUpdate(BaseModel):
    status: LeadStatus | None = None
    assigned_to: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=4000)
    next_follow_up_at: datetime | None = None


class AdminCredentials(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=200)
    consent: bool

    @field_validator("consent")
    @classmethod
    def require_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError("请先同意隐私政策")
        return value


class AdminUser(BaseModel):
    username: str


class EmailCodeRequest(BaseModel):
    email: EmailStr
    purpose: Literal["login", "register"]
    consent: bool

    @field_validator("consent")
    @classmethod
    def require_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError("请先同意隐私政策")
        return value


class EmailCodeResponse(BaseModel):
    success: bool
    message: str
    expires_in: int
    resend_after: int
    delivery: Literal["smtp", "console"]
    new_user: bool = False


class EmailCodeVerify(BaseModel):
    email: EmailStr
    code: str = Field(pattern=r"^\d{6}$")
    purpose: Literal["login", "register"]
    name: str | None = Field(default=None, min_length=2, max_length=80)
    consent: bool

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value

    @field_validator("consent")
    @classmethod
    def require_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError("请先同意隐私政策")
        return value


class WorkbenchUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    onboarding_completed: bool
    created_at: datetime
    last_login_at: datetime | None


class UserAuthResponse(BaseModel):
    user: WorkbenchUser


class UserProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    complete_onboarding: bool = True

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value


class OzonStoreConnectRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    client_id: str = Field(min_length=3, max_length=80)
    api_key: str = Field(min_length=16, max_length=300)

    @field_validator("name", "client_id", "api_key")
    @classmethod
    def strip_store_credentials(cls, value: str) -> str:
        return value.strip()


class OzonStoreRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    client_id: str
    status: str
    product_count: int | None
    last_synced_at: datetime | None
    last_error: str | None
    created_at: datetime


class OzonStoreListResponse(BaseModel):
    items: list[OzonStoreRecord]
    total: int
    query: str = ""


class FeedbackItemRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    category: str
    enabled: bool
    sort_order: int
    created_at: datetime
    updated_at: datetime | None


class FeedbackItemCreate(BaseModel):
    text: str = Field(min_length=4, max_length=240)
    category: str = Field(default="客户反馈", min_length=2, max_length=40)
    enabled: bool = True
    sort_order: int = Field(default=0, ge=0, le=9999)

    @field_validator("text", "category")
    @classmethod
    def strip_feedback_text(cls, value: str) -> str:
        return value.strip()


class FeedbackItemUpdate(BaseModel):
    text: str | None = Field(default=None, min_length=4, max_length=240)
    category: str | None = Field(default=None, min_length=2, max_length=40)
    enabled: bool | None = None
    sort_order: int | None = Field(default=None, ge=0, le=9999)

    @field_validator("text", "category")
    @classmethod
    def strip_feedback_text(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value


class FeedbackSettingsUpdate(BaseModel):
    display_count: int = Field(ge=1, le=20)
    playback_seconds: int = Field(ge=12, le=120)


class FeedbackPayload(BaseModel):
    items: list[FeedbackItemRecord]
    display_count: int
    playback_seconds: int


IssueStatus = Literal["new", "in_progress", "resolved", "closed"]


class IssueFeedbackCreate(BaseModel):
    category: str = Field(min_length=2, max_length=40)
    subject: str = Field(min_length=4, max_length=120)
    description: str = Field(min_length=10, max_length=2000)
    contact: str | None = Field(default=None, max_length=200)

    @field_validator("category", "subject", "description", "contact")
    @classmethod
    def strip_issue_text(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value


class IssueFeedbackUpdate(BaseModel):
    status: IssueStatus
    admin_notes: str | None = Field(default=None, max_length=4000)

    @field_validator("admin_notes")
    @classmethod
    def strip_admin_notes(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value


class IssueFeedbackRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    user_email: str
    category: str
    subject: str
    description: str
    contact: str | None
    status: IssueStatus
    admin_notes: str | None
    created_at: datetime
    updated_at: datetime | None


class ShippingQuoteRequest(BaseModel):
    package_weight_g: int = Field(ge=1, le=50_000)
    length_cm: float = Field(gt=0, le=250)
    width_cm: float = Field(gt=0, le=250)
    height_cm: float = Field(gt=0, le=250)
    goods_value_cny: float = Field(ge=0, le=10_000_000)
    cny_per_rub: float = Field(gt=0, le=10)
    carrier_brand: str | None = Field(default=None, max_length=40)

    @field_validator("carrier_brand")
    @classmethod
    def strip_carrier_brand(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class ShippingQuotePlan(BaseModel):
    quote_id: int | None = None
    mode: str
    service_type: str
    category_en: str | None = None
    category_cn: str | None = None
    pickup_price: float | None = None
    door_price: float | None = None
    pickup_base_price_cny: float | None = None
    door_base_price_cny: float | None = None
    pickup_price_per_kg_cny: float | None = None
    door_price_per_kg_cny: float | None = None
    actual_weight_kg: float | None = None
    volume_weight_kg: float | None = None
    billing_weight_kg: float | None = None
    charge_by: str | None = None
    billing_rule: str | None = None
    billing_formula: str | None = None
    transit_time: str | None = None
    weight_min_kg: float | None = None
    weight_max_kg: float | None = None
    goods_value_min_rub: float | None = None
    goods_value_max_rub: float | None = None
    max_side_cm: float | None = None
    max_side_sum_cm: float | None = None
    volume_divisor: int | None = None


class ShippingCarrierQuote(BaseModel):
    carrier_brand: str
    plans: list[ShippingQuotePlan]


class ShippingQuoteResponse(BaseModel):
    success: bool
    carriers: list[ShippingCarrierQuote]
    quote_count: int
    fetched_at: datetime
    cached: bool = False
    stale: bool = False
    source_name: str
    source_url: str
    notice: str
    warning: str | None = None


class ExchangeRateResponse(BaseModel):
    base_currency: str
    quote_currency: str
    cny_per_rub: float
    rub_per_cny: float
    official_date: str
    source_name: str
    source_url: str
    fetched_at: datetime
    cached: bool
    update_frequency: str
    notice: str


class CountItem(BaseModel):
    label: str
    count: int


class DashboardStats(BaseModel):
    total: int
    today: int
    last_7_days: int
    last_30_days: int
    sites: list[CountItem]
    statuses: list[CountItem]
    top_keywords: list[CountItem]


class BaiduConversionRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    event_type: str
    new_type: int | None
    logid_url: str
    status: str
    attempt_count: int
    http_status: int | None
    response_body: str | None
    error_message: str | None
    sent_at: datetime | None
    created_at: datetime
    updated_at: datetime | None
