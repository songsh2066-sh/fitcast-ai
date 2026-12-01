"""삭제한 지 30일이 지난 아이템을 영구 삭제한다 (FR-WRD-05: 30일간 복구 가능).

DB 행과 사진(items/{user_id}/{item_id}/)을 함께 지운다. 코디에 들어 있던 아이템은
outfit_items의 외래 키 규칙대로 '삭제된 아이템'으로 남는다.

사용법 (backend 폴더에서):
    python -m scripts.purge_deleted_items            # 30일 지난 삭제 아이템
    python -m scripts.purge_deleted_items --dry-run  # 지울 대상만 보여 줌

배포 때(19일차) 하루 한 번 자동으로 돌게 한다.
"""
import argparse
import sys

import psycopg

from app.config import get_settings
from app.items.routes import RESTORE_DAYS, item_keys
from app.storage import get_storage


def purge(days: int = RESTORE_DAYS, dry_run: bool = False) -> int:
    storage = get_storage()
    with psycopg.connect(get_settings().database_url) as conn:
        rows = conn.execute(
            "SELECT id, user_id FROM clothing_items WHERE status = 'deleted'"
            " AND deleted_at <= now() - make_interval(days => %s)", (days,)).fetchall()
        if dry_run:
            return len(rows)
        for item_id, user_id in rows:
            conn.execute("DELETE FROM clothing_items WHERE id = %s", (item_id,))
            for key in item_keys(user_id, item_id).values():
                storage.delete(key)
        conn.commit()
    return len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--days", type=int, default=RESTORE_DAYS)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    n = purge(args.days, args.dry_run)
    print(f"{'지울 대상' if args.dry_run else '영구 삭제'}: {n}개 ({args.days}일 지난 삭제 아이템)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
