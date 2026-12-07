from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Ozon管家统一业务平台"
    environment: str = "development"
    api_prefix: str = "/api"
    database_url: str = (
        "mysql+aiomysql://hry:hry_password@127.0.0.1:3306/"
        "hry_site?charset=utf8mb4"
    )
    redis_url: str = "redis://127.0.0.1:6379/0"
    cors_origins: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:5173,http://127.0.0.1:5173"
    )
    ip_hash_salt: str = Field(default="change-me-before-production")
    admin_username: str = Field(default="admin")
    admin_password: str = Field(default="change-me-admin-password")
    admin_password_hash: str = Field(default="")
    session_secret: str = Field(default="change-me-session-secret")
    jwt_issuer: str = "ozon-manager-api"
    jwt_user_audience: str = "ozon-manager-workbench"
    jwt_admin_audience: str = "ozon-manager-ops"
    jwt_leeway_seconds: int = Field(default=10, ge=0, le=60)
    admin_cookie_secure: bool = False
    lead_rate_limit: int = 5
    lead_rate_window_seconds: int = 3600
    login_rate_limit: int = 10
    login_rate_window_seconds: int = 900
    user_session_seconds: int = 7 * 24 * 60 * 60
    user_cookie_secure: bool = False
    email_code_ttl_seconds: int = 10 * 60
    email_code_cooldown_seconds: int = 60
    email_code_max_attempts: int = 5
    email_code_ip_hourly_limit: int = 300
    email_code_email_hourly_limit: int = 200
    email_delivery_mode: str = "console"
    smtp_host: str = ""
    smtp_port: int = 465
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_from_name: str = "Ozon管家"
    smtp_use_ssl: bool = True
    smtp_starttls: bool = False
    public_base_url: str = "https://ozon.fengcv.cn"
    baidu_ocpc_enabled: bool = False
    baidu_ocpc_token: str = ""
    baidu_ocpc_api_url: str = (
        "https://ocpc.baidu.com/ocpcapi/api/uploadConvertData"
    )
    baidu_ocpc_form_type: str = ""
    baidu_ocpc_valid_type: str = ""
    baidu_ocpc_deal_type: str = ""
    baidu_ocpc_timeout_seconds: int = 10
    baidu_ocpc_retry_count: int = 3
    shipping_quote_api_url: str = (
        "https://ozon.bcserp.com/prod-api/"
        "public/logisticsQuote/calculate/allCarriers"
    )
    shipping_quote_official_url: str = (
        "https://ozon.bcserp.com/knowledge/logisticsQuote"
    )
    shipping_quote_timeout_seconds: float = 15.0
    shipping_quote_cache_seconds: int = 300
    exchange_rate_api_url: str = "https://www.cbr.ru/scripts/XML_daily.asp"
    exchange_rate_timeout_seconds: float = 12.0
    exchange_rate_cache_seconds: int = 1800
    ozon_seller_api_url: str = "https://api-seller.ozon.ru"
    ozon_store_api_timeout_seconds: float = 20.0
    privacy_policy_version: str = "2026-12-03"
    privacy_policy_url: str = "/privacy/"
    data_retention_days: int = 180

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.environment.lower() != "production":
            return self
        insecure_values = {
            "",
            "change-me-session-secret",
            "change-me-before-production",
        }
        if self.session_secret in insecure_values or len(self.session_secret) < 32:
            raise ValueError(
                "SESSION_SECRET must be a random secret of at least 32 characters"
            )
        if self.public_base_url.startswith("https://"):
            if not self.user_cookie_secure or not self.admin_cookie_secure:
                raise ValueError(
                    "Secure cookies must be enabled for an HTTPS production site"
                )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
