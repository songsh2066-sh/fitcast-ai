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


def test_db_down_answers_fast_with_db_unavailable(client, monkeypatch):
    """DB가 꺼져 있으면 30초 기다리지 않고 503 DB_UNAVAILABLE (화면이 8초 안에 이유를 보여 줄 수 있게)."""
    import time

    from psycopg_pool import ConnectionPool

    from app import db
    dead = ConnectionPool("postgresql://fitcast:fitcast@127.0.0.1:1/fitcast", min_size=1, max_size=1, timeout=1,
                          open=False, kwargs={"connect_timeout": 1})
    dead.open(wait=False)
    monkeypatch.setattr(db, "_pool", dead)
    started = time.monotonic()
    client.cookies.set("fc_session", "x" * 43)
    r = client.get("/api/me")
    dead.close(timeout=0)
    assert r.status_code == 503 and r.json()["code"] == "DB_UNAVAILABLE"
    assert time.monotonic() - started < 5
