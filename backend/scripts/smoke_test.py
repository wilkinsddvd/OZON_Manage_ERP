"""Run against real MySQL and Redis test instances."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app
from app.config import get_settings


with TestClient(app) as client:
    health = client.get("/api/health")
    assert health.status_code == 200, health.text
    assert health.json()["status"] == "ok"
    assert health.json()["mysql"] is True
    assert health.json()["redis"] is True

    lead = client.post(
        "/api/leads",
        json={
            "site": "hry",
            "name": "集成测试",
            "company": "花若印测试公司",
            "phone": "13800138000",
            "email": "qa@example.com",
            "market": "俄罗斯",
            "message": "验证 MySQL、Redis 和线索接口",
            "consent": True,
            "source": "smoke-test",
        },
    )
    assert lead.status_code == 201, lead.text
    lead_id = lead.json()["lead_id"]

    settings = get_settings()
    login = client.post(
        "/api/admin/login",
        json={
            "username": settings.admin_username,
            "password": settings.admin_password,
            "consent": True,
        },
    )
    assert login.status_code == 200, login.text

    records = client.get("/api/admin/leads")
    assert records.status_code == 200, records.text
    assert any(item["id"] == lead_id for item in records.json()["items"])

print("FastAPI + MySQL + Redis smoke test passed")
