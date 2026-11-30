"""저장하지 않은 업로드(tmp/)를 지운다. 기본은 24시간이 지난 파일.

사용법 (backend 폴더에서):
    python -m scripts.cleanup_uploads            # 24시간 지난 업로드 삭제
    python -m scripts.cleanup_uploads --hours 1  # 1시간 지난 업로드 삭제

배포 때(19일차) 하루 한 번 자동으로 돌게 한다.
"""
import argparse
import sys

from app.config import get_settings
from app.storage import get_storage


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--hours", type=float, default=get_settings().upload_ttl_hours)
    args = parser.parse_args()
    n = get_storage().purge_tmp_older_than(int(args.hours * 3600))
    print(f"지운 파일: {n}개 ({args.hours}시간 지난 업로드)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
