"""db/schema.sql을 DATABASE_URL의 DB에 적용한다.

사용법 (backend 폴더에서):
    python -m scripts.apply_schema          # 테이블이 없을 때만 적용
    python -m scripts.apply_schema --reset  # 로컬 개발 DB를 비우고 다시 적용 (확인 문구 필요)

--reset은 public 스키마를 통째로 지운다. APP_ENV가 local이 아니면 거부한다.
"""
import argparse
import sys
from pathlib import Path

import psycopg

from app.config import get_settings

SCHEMA = Path(__file__).resolve().parents[2] / "db" / "schema.sql"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reset", action="store_true", help="로컬 DB의 public 스키마를 지우고 다시 적용")
    parser.add_argument("--yes", action="store_true", help="--reset 확인 질문을 건너뛴다 (CI용)")
    args = parser.parse_args()

    settings = get_settings()
    print("DB에 연결하는 중...", flush=True)
    try:
        conn = psycopg.connect(settings.database_url, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as e:
        print("DB에 연결하지 못했습니다. 'docker compose ps'로 db가 healthy인지 확인하세요.", file=sys.stderr)
        where = settings.database_url.split("@")[-1]
        print(f"  주소: {where}  오류: {str(e).strip().splitlines()[0]}", file=sys.stderr)
        return 3
    with conn:
        exists = conn.execute("SELECT to_regclass('public.users') IS NOT NULL").fetchone()[0]

        if args.reset:
            if settings.app_env not in ("local", "ci"):
                print(f"APP_ENV={settings.app_env}: --reset은 local·ci에서만 쓸 수 있습니다.", file=sys.stderr)
                return 2
            if not args.yes and input("로컬 DB의 모든 테이블을 지웁니다. 계속하려면 reset 입력: ") != "reset":
                print("취소했습니다.")
                return 1
            conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
            exists = False

        if exists:
            print("이미 적용되어 있습니다 (users 테이블 있음). 다시 적용하려면 --reset.")
            return 0

        conn.execute(SCHEMA.read_text(encoding="utf-8"))
        count = conn.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'"
        ).fetchone()[0]
        print(f"적용했습니다: 테이블 {count}개 ({SCHEMA.name})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
