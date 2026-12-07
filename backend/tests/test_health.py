from unittest.mock import AsyncMock, patch

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import get_db
from app.main import app
from app.models import Lead
from app.baidu_conversion import build_logid_url


@pytest.fixture(scope="module")
def client():
    with patch("app.main.init_database", new=AsyncMock()):
        with TestClient(app) as test_client:
            yield test_client


def test_both_site_pages_are_available(client: TestClient) -> None:
    hry = client.get("/api/site", params={"site": "hry"})
    ozon = client.get("/api/site", params={"site": "ozon"})

    assert hry.status_code == 200
    assert ozon.status_code == 200
    assert hry.json()["brand"]["product"] == "Ozon 自动化选品与运营桌面端"
    assert ozon.json()["brand"]["product"] == "Ozon 自动化运营系统与全程合作"


def test_keyword_landing_mapping_for_both_sites(client: TestClient) -> None:
    hry = client.get(
        "/api/site",
        params={"site": "hry", "kw": "Ozon 店铺自动上架"},
    )
    ozon = client.get(
        "/api/site",
        params={"site": "ozon", "kw": "区域代理"},
    )

    assert hry.json()["landing"]["slug"] == "ozon-erp"
    assert ozon.json()["landing"]["slug"] == "partner"


def test_lead_validation(client: TestClient) -> None:
    response = client.post(
        "/api/leads",
        json={
            "site": "hry",
            "name": "张三",
            "company": "测试公司",
            "phone": "13800138000",
            "market": "俄罗斯",
            "consent": False,
        },
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error_code"] == "VALIDATION_ERROR"
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["request_id"]
    assert response.headers["X-Request-ID"] == body["request_id"]


def test_auth_error_has_stable_code_and_request_id(client: TestClient) -> None:
    response = client.get(
        "/api/auth/me",
        headers={"X-Request-ID": "test-request-01"},
    )
    assert response.status_code == 401
    body = response.json()
    assert body["error_code"] == "AUTH_REQUIRED"
    assert body["request_id"] == "test-request-01"
    assert body["error"]["message"] == "请先登录"
    assert response.headers["X-Request-ID"] == "test-request-01"


def test_lead_keeps_site_and_baidu_attribution(client: TestClient) -> None:
    class FakeSession:
        def __init__(self) -> None:
            self.lead = None

        def add(self, lead) -> None:
            self.lead = lead

        async def commit(self) -> None:
            return None

        async def refresh(self, lead) -> None:
            lead.id = 101

        async def rollback(self) -> None:
            return None

    fake_session = FakeSession()

    async def override_db():
        yield fake_session

    app.dependency_overrides[get_db] = override_db
    try:
        with (
            patch(
                "app.main.enforce_lead_rate_limit",
                new=AsyncMock(return_value="ip-hash"),
            ),
            patch(
                "app.main.report_baidu_conversion",
                new=AsyncMock(),
            ) as report_conversion,
        ):
            response = client.post(
                "/api/leads",
                json={
                    "site": "ozon",
                    "name": "张三",
                    "company": "测试公司",
                    "phone": "13800138000",
                    "market": "俄罗斯",
                    "message": "希望接入 Agent 团队",
                    "consent": True,
                    "source": "baidu:partner",
                    "landing_page": "/lp/partner",
                    "landing_url": (
                        "https://ozon.fengcv.cn/recruit/lp/partner"
                        "?kw=Ozon招商合作&bd_vid=click-001"
                    ),
                    "keyword": "Ozon招商合作",
                    "bd_vid": "click-001",
                },
            )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 201
    assert fake_session.lead.site == "ozon"
    assert fake_session.lead.keyword == "Ozon招商合作"
    assert fake_session.lead.bd_vid == "click-001"
    assert fake_session.lead.landing_url.startswith("https://ozon.fengcv.cn")
    assert fake_session.lead.consent_version == get_settings().privacy_policy_version
    assert fake_session.lead.consented_at is not None
    assert fake_session.lead.privacy_policy_url == "/privacy/"
    report_conversion.assert_awaited_once_with(101, "form")


def test_baidu_logid_url_keeps_click_parameters() -> None:
    lead = Lead(
        site="ozon",
        name="张三",
        company="测试公司",
        phone="13800138000",
        market="俄罗斯",
        landing_url="https://ozon.fengcv.cn/recruit/?kw=Ozon",
        landing_page="/recruit/",
        bd_vid="click-001",
    )
    result = build_logid_url(lead)
    assert "kw=Ozon" in result
    assert "bd_vid=click-001" in result


def test_admin_login_and_session(client: TestClient) -> None:
    settings = get_settings()
    with (
        patch("app.main.increment_rate_key", new=AsyncMock()),
        patch("app.main.verify_admin_password", return_value=True),
    ):
        response = client.post(
            "/api/admin/login",
            json={
                "username": settings.admin_username,
                "password": "test-password",
                "consent": True,
            },
        )
    assert response.status_code == 200
    set_cookie = response.headers.get("set-cookie", "").lower()
    assert "httponly" in set_cookie
    assert "samesite=strict" in set_cookie
    token = client.cookies.get("ozon_admin_session")
    claims = jwt.decode(token, options={"verify_signature": False})
    assert claims["typ"] == "admin"
    assert claims["aud"] == get_settings().jwt_admin_audience
    me = client.get("/api/admin/me")
    assert me.status_code == 200
    assert me.json()["username"] == settings.admin_username
    client.delete("/api/admin/logout")
    assert client.get("/api/admin/me").status_code == 401


def test_admin_login_requires_privacy_consent(client: TestClient) -> None:
    settings = get_settings()
    response = client.post(
        "/api/admin/login",
        json={
            "username": settings.admin_username,
            "password": "test-password",
            "consent": False,
        },
    )
    assert response.status_code == 422


def test_admin_requires_login(client: TestClient) -> None:
    response = client.get("/api/admin/leads")
    assert response.status_code == 401


def test_cross_site_mutation_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/auth/email-code",
        headers={"Origin": "https://attacker.example"},
        json={
            "email": "buyer@example.com",
            "purpose": "login",
            "consent": True,
        },
    )
    assert response.status_code == 403
    assert response.json()["error_code"] == "CSRF_ORIGIN_REJECTED"
