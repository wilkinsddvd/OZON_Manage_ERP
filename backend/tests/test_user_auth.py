import asyncio
from datetime import timedelta
from unittest.mock import AsyncMock

import pytest
import jwt
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.database import Base, get_db
from app import user_auth
from app import ozon_stores
from app import shipping_quotes
from app.security import USER_TOKEN_TYPE, create_access_token


@pytest.fixture()
def auth_client(tmp_path, monkeypatch):
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'auth.db'}"
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def prepare_database() -> None:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def override_db():
        async with session_factory() as session:
            yield session

    asyncio.run(prepare_database())
    test_app = FastAPI()
    test_app.include_router(user_auth.router)
    test_app.include_router(ozon_stores.router)
    test_app.include_router(shipping_quotes.router)
    test_app.dependency_overrides[get_db] = override_db
    sent_codes: dict[str, str] = {}

    async def fake_send(email: str, code: str) -> str:
        sent_codes[email] = code
        return "console"

    monkeypatch.setattr(user_auth, "_rate_limit", AsyncMock())
    monkeypatch.setattr(user_auth, "send_verification_email", fake_send)
    monkeypatch.setattr(user_auth.secrets, "randbelow", lambda _: 123456)

    with TestClient(test_app) as client:
        yield client, sent_codes

    asyncio.run(engine.dispose())


def test_email_code_requires_privacy_consent(auth_client) -> None:
    client, _ = auth_client
    response = client.post(
        "/api/auth/email-code",
        json={
            "email": "buyer@example.com",
            "purpose": "login",
            "consent": False,
        },
    )
    assert response.status_code == 422


def test_future_legacy_created_at_does_not_extend_cooldown(
    auth_client,
    monkeypatch,
) -> None:
    client, _ = auth_client
    current_time = user_auth._utcnow()
    monkeypatch.setattr(
        user_auth,
        "_utcnow",
        lambda: current_time + timedelta(hours=8),
    )
    first = client.post(
        "/api/auth/email-code",
        json={
            "email": "timezone@example.com",
            "purpose": "login",
            "consent": True,
        },
    )
    assert first.status_code == 200

    monkeypatch.setattr(user_auth, "_utcnow", lambda: current_time)
    second = client.post(
        "/api/auth/email-code",
        json={
            "email": "timezone@example.com",
            "purpose": "login",
            "consent": True,
        },
    )
    assert second.status_code == 200


def test_email_code_registration_and_workbench(auth_client, monkeypatch) -> None:
    client, sent_codes = auth_client
    unauthorized = client.get("/api/workbench/overview")
    assert unauthorized.status_code == 401

    response = client.post(
        "/api/auth/email-code",
        json={
            "email": "buyer@example.com",
            "purpose": "login",
            "consent": True,
        },
    )
    assert response.status_code == 200
    assert response.json()["new_user"] is True
    assert sent_codes["buyer@example.com"] == "123456"

    verified = client.post(
        "/api/auth/email-verify",
        json={
            "email": "buyer@example.com",
            "code": "123456",
            "purpose": "login",
            "name": None,
            "consent": True,
        },
    )
    assert verified.status_code == 200
    assert verified.json()["user"]["email"] == "buyer@example.com"
    assert verified.json()["user"]["onboarding_completed"] is False
    set_cookie = verified.headers.get("set-cookie", "").lower()
    assert "httponly" in set_cookie
    assert "samesite=strict" in set_cookie
    session_cookies = verified.cookies

    token = client.cookies.get(user_auth.USER_COOKIE)
    assert token
    claims = jwt.decode(token, options={"verify_signature": False})
    assert claims["typ"] == "user"
    assert claims["aud"] == user_auth.settings.jwt_user_audience
    assert claims["exp"] > claims["iat"]
    assert claims["jti"]

    client.cookies.clear()
    client.cookies.set(
        user_auth.USER_COOKIE,
        f"{token[:-2]}xx",
        path="/",
    )
    assert client.get("/api/auth/me").status_code == 401
    client.cookies.clear()
    expired_token = create_access_token(
        subject=str(verified.json()["user"]["id"]),
        token_type=USER_TOKEN_TYPE,
        lifetime_seconds=-30,
        audience=user_auth.settings.jwt_user_audience,
        extra_claims={"email": "buyer@example.com"},
    )
    client.cookies.set(user_auth.USER_COOKIE, expired_token, path="/")
    assert client.get("/api/auth/me").status_code == 401
    client.cookies.clear()
    client.cookies.update(session_cookies)

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["name"] == "buyer"

    overview = client.get("/api/workbench/overview")
    assert overview.status_code == 200
    assert [item["key"] for item in overview.json()["modules"]] == [
        "commission",
        "stores",
        "plugins",
    ]
    assert len(overview.json()["plugins"]) >= 4

    feedback = client.get("/api/workbench/feedback")
    assert feedback.status_code == 200
    assert feedback.json()["display_count"] == 8
    assert len(feedback.json()["items"]) >= 5
    assert all(item["enabled"] for item in feedback.json()["items"])

    issue = client.post(
        "/api/workbench/issue-feedback",
        json={
            "category": "功能异常",
            "subject": "佣金查询结果异常",
            "description": "查询 1280 卢布时，佣金档位没有按预期更新。",
            "contact": "buyer@example.com",
        },
    )
    assert issue.status_code == 201
    assert issue.json()["status"] == "new"
    issue_list = client.get("/api/workbench/issue-feedback")
    assert issue_list.status_code == 200
    assert issue_list.json()[0]["subject"] == "佣金查询结果异常"

    profile = client.patch(
        "/api/auth/profile",
        json={"name": "新昵称", "complete_onboarding": True},
    )
    assert profile.status_code == 200
    assert profile.json()["user"]["name"] == "新昵称"
    assert profile.json()["user"]["onboarding_completed"] is True

    plugins = client.get("/api/plugins")
    assert plugins.status_code == 200
    assert {item["key"] for item in plugins.json()["items"]} >= {
        "qinghu-ai",
        "feikua",
        "captanai",
    }
    click = client.post("/api/plugins/qinghu-ai/click")
    assert click.status_code == 200
    assert click.json()["url"].startswith("https://")

    async def fake_product_count(client_id: str, api_key: str) -> int:
        assert client_id == "seller-client-1"
        assert api_key == "test-api-key-123456"
        return 37

    monkeypatch.setattr(
        ozon_stores,
        "fetch_product_count",
        fake_product_count,
    )
    connected = client.post(
        "/api/ozon/stores",
        json={
            "name": "俄罗斯主店",
            "client_id": "seller-client-1",
            "api_key": "test-api-key-123456",
        },
    )
    assert connected.status_code == 201
    store = connected.json()
    assert store["name"] == "俄罗斯主店"
    assert store["product_count"] == 37
    assert "api_key" not in store

    searched = client.get("/api/ozon/stores", params={"q": "主店"})
    assert searched.status_code == 200
    assert searched.json()["total"] == 1
    assert searched.json()["items"][0]["client_id"] == "seller-client-1"

    refreshed = client.post(
        f"/api/ozon/stores/{store['id']}/refresh",
    )
    assert refreshed.status_code == 200
    assert refreshed.json()["status"] == "active"

    async def fake_shipping_quotes(payload):
        return {
            "success": True,
            "carriers": [
                {
                    "carrier_brand": "CEL",
                    "plans": [
                        {
                            "quote_id": 1,
                            "mode": "Economy",
                            "service_type": "Economy",
                            "category_en": "Small",
                            "category_cn": "小件",
                            "pickup_price": 18.5,
                            "door_price": 20.0,
                            "actual_weight_kg": 0.5,
                            "volume_weight_kg": None,
                            "billing_weight_kg": None,
                            "charge_by": "实重计费",
                            "billing_rule": "实重计费",
                            "billing_formula": None,
                            "transit_time": "17-29",
                        }
                    ],
                }
            ],
            "quote_count": 1,
            "fetched_at": "2026-12-06T10:00:00Z",
            "cached": False,
            "stale": False,
            "source_name": "卖家国度物流运费",
            "source_url": "https://ozon.bcserp.com/knowledge/logisticsQuote",
            "notice": "实际以承运商最终结算为准。",
            "warning": None,
        }

    monkeypatch.setattr(
        shipping_quotes,
        "get_shipping_quotes",
        fake_shipping_quotes,
    )
    quote = client.post(
        "/api/workbench/shipping-quotes",
        json={
            "package_weight_g": 500,
            "length_cm": 20,
            "width_cm": 15,
            "height_cm": 10,
            "goods_value_cny": 128,
            "cny_per_rub": 0.085,
        },
    )
    assert quote.status_code == 200
    assert quote.json()["carriers"][0]["plans"][0]["pickup_price"] == 18.5

    client.delete("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401


def test_explicit_email_registration_still_available(auth_client) -> None:
    client, sent_codes = auth_client
    code_response = client.post(
        "/api/auth/email-code",
        json={
            "email": "register@example.com",
            "purpose": "register",
            "consent": True,
        },
    )
    assert code_response.status_code == 200
    assert code_response.json()["new_user"] is True
    assert sent_codes["register@example.com"] == "123456"

    response = client.post(
        "/api/auth/email-verify",
        json={
            "email": "register@example.com",
            "code": "123456",
            "purpose": "register",
            "name": "注册用户",
            "consent": True,
        },
    )
    assert response.status_code == 200
    assert response.json()["user"]["name"] == "注册用户"
    assert response.json()["user"]["onboarding_completed"] is False
