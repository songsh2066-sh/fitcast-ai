"""사진 저장소 (FR-WRD-01, NFR-11).

키 규칙
- 업로드 원본: tmp/{user_id}/{YYYYMMDD}/{upload_id}.{jpg|png|heic|webp}  (저장하지 않으면 24시간 뒤 삭제)
- 변환본:     tmp/{user_id}/{YYYYMMDD}/{upload_id}/original.webp, display.webp, thumb.webp
- 아이템 저장(8일차) 때 items/{user_id}/{item_id}/... 로 옮긴다.

브라우저는 서명 URL로만 파일을 올리고 본다. 서명은 키·동작·만료 시각·Content-Type·최대 크기를
HMAC-SHA256으로 묶어 URL을 고치면 무효가 된다. 지금은 LocalStorage(백엔드가 파일로 저장)이고,
배포 때 같은 인터페이스로 S3 호환 저장소를 붙인다.
"""
import hashlib
import hmac
import re
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode

from .config import Settings, get_settings

KEY_PATTERN = re.compile(r"^(tmp|items)/[0-9a-f-]{36}/[A-Za-z0-9._/-]{1,200}$")


class InvalidKey(ValueError):
    pass


def check_key(key: str) -> str:
    if not KEY_PATTERN.fullmatch(key) or ".." in key or "//" in key:
        raise InvalidKey(key)
    return key


@dataclass(frozen=True)
class SignedUrl:
    url: str
    expires_at: datetime


def _sign(secret: bytes, *parts: str) -> str:
    return hmac.new(secret, "\n".join(parts).encode(), hashlib.sha256).hexdigest()


class LocalStorage:
    """백엔드 서버의 폴더에 파일로 저장한다 (로컬 개발과 데모용)."""

    def __init__(self, root: str | Path, secret: bytes):
        self.root = Path(root).resolve()
        self.secret = secret

    # --- 파일 ---------------------------------------------------------------
    def _path(self, key: str) -> Path:
        p = (self.root / check_key(key)).resolve()
        if self.root not in p.parents:
            raise InvalidKey(key)
        return p

    def put(self, key: str, data: bytes) -> None:
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".part")
        tmp.write_bytes(data)
        tmp.replace(p)  # 다 쓴 뒤에 이름을 바꿔, 반쯤 쓴 파일이 보이지 않게 한다

    def get(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def count_prefix(self, prefix: str, suffixes: tuple[str, ...]) -> int:
        """prefix 폴더 바로 아래에서 확장자가 맞는 파일 수 (하루 업로드 수 계산용)."""
        d = self.root / prefix
        if not d.is_dir():
            return 0
        return sum(1 for f in d.iterdir() if f.is_file() and f.suffix.lower() in suffixes)

    def purge_tmp_older_than(self, seconds: int) -> int:
        """저장하지 않은 업로드(tmp/) 중 오래된 파일을 지운다. 지운 파일 수를 돌려준다."""
        cutoff = time.time() - seconds
        n = 0
        tmp = self.root / "tmp"
        if not tmp.is_dir():
            return 0
        for f in sorted(tmp.rglob("*"), reverse=True):
            if f.is_file() and f.stat().st_mtime < cutoff:
                f.unlink()
                n += 1
            elif f.is_dir() and not any(f.iterdir()):
                f.rmdir()
        return n

    # --- 서명 URL -----------------------------------------------------------
    def upload_url(self, key: str, content_type: str, max_bytes: int, ttl_seconds: int) -> SignedUrl:
        exp = int(time.time()) + ttl_seconds
        sig = _sign(self.secret, "PUT", check_key(key), str(exp), content_type, str(max_bytes))
        q = urlencode({"key": key, "exp": exp, "ct": content_type, "max": max_bytes, "sig": sig})
        return SignedUrl(f"/api/storage/upload?{q}", datetime.fromtimestamp(exp, UTC))

    def view_url(self, key: str, ttl_seconds: int) -> SignedUrl:
        # 같은 시간대(10분 단위)에는 같은 URL이 나오게 만료 시각을 올림해 브라우저 캐시를 살린다
        exp = (int(time.time()) + ttl_seconds) // 600 * 600 + 600
        sig = _sign(self.secret, "GET", check_key(key), str(exp))
        q = urlencode({"key": key, "exp": exp, "sig": sig})
        return SignedUrl(f"/api/storage/file?{q}", datetime.fromtimestamp(exp, UTC))

    def verify(self, method: str, key: str, exp: int, sig: str, *extra: str) -> bool:
        if exp < time.time():
            return False
        try:
            check_key(key)
        except InvalidKey:
            return False
        expected = _sign(self.secret, method, key, str(exp), *extra)
        return hmac.compare_digest(expected, sig)


_storage: LocalStorage | None = None


def get_storage(settings: Settings | None = None) -> LocalStorage:
    global _storage
    s = settings or get_settings()
    if _storage is None or settings is not None:
        if s.storage_backend != "local":
            raise RuntimeError(f"지원하지 않는 저장소: {s.storage_backend}")
        _storage = LocalStorage(Path(s.storage_dir), s.signing_key)
    return _storage
