import os
import tempfile

# 테스트용 사진 저장 폴더 (app을 불러오기 전에 정해야 설정에 반영된다)
os.environ.setdefault("STORAGE_DIR", tempfile.mkdtemp(prefix="fitcast-storage-"))

import psycopg
import pytest
from fastapi.testclient import TestClient

from app import db
from app.config import get_settings

ORIGIN = {"Origin": "http://localhost:3000"}


@pytest.fixture
def need_db():
    if not db.ping():
        pytest.skip("DB 연결 없음")
    # 테스트마다 사용자 관련 데이터를 비운다 (CASCADE로 세션·동의·설정까지)
    with psycopg.connect(get_settings().database_url) as conn:
        conn.execute("TRUNCATE users CASCADE")


@pytest.fixture
def client(need_db):
    with TestClient(__import__("app.main", fromlist=["app"]).app, follow_redirects=False) as c:
        yield c


def sql(query: str, params: tuple = ()):
    """테스트용 직접 조회."""
    with psycopg.connect(get_settings().database_url) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall() if cur.description else None


def login(client: TestClient, provider: str = "kakao", user: int = 1, next_path: str | None = None):
    """개발용 가짜 제공자로 로그인하고 콜백 응답을 돌려준다."""
    params = {"next": next_path} if next_path else {}
    r = client.get(f"/api/auth/{provider}/login", params=params)
    assert r.status_code == 302, r.text
    authorize = r.headers["location"]
    assert authorize.startswith(f"/api/auth/dev/{provider}/authorize")
    r = client.get(authorize + f"&user={user}")
    assert r.status_code == 302
    return client.get(r.headers["location"])


def agree_all(client: TestClient):
    body = {"consents": [{"type": t, "version": "2026-11"} for t in ("terms", "privacy", "location")]}
    return client.post("/api/me/consents", json=body, headers=ORIGIN)
