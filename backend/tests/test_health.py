"""상태 확인 API 테스트.

DB가 연결되어 있으면 200·db=ok, 연결이 없으면 503·db=error를 확인한다.
"""
from fastapi.testclient import TestClient

from app import db
from app.main import app
from contract.schemas import Health

client = TestClient(app)


def test_health_matches_contract():
    res = client.get("/api/health")
    body = Health.model_validate(res.json())  # 계약 형식과 같아야 한다
    if db.ping():
        assert res.status_code == 200
        assert body.status == "ok" and body.db == "ok"
    else:
        assert res.status_code == 503
        assert body.status == "degraded" and body.db == "error"


def test_health_when_db_down(monkeypatch):
    monkeypatch.setattr(db, "ping", lambda timeout=2.0: False)
    res = client.get("/api/health")
    assert res.status_code == 503
    assert res.json()["db"] == "error"


def test_openapi_has_health():
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/health" in paths
