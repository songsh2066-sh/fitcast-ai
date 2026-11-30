"""사진 변환 (FR-WRD-01, NFR-05, NFR-11).

올린 사진(JPEG, PNG, HEIC, WebP)을 읽어
- 휴대폰 사진의 회전 정보(EXIF Orientation)대로 바로 세우고,
- EXIF(촬영 위치 GPS 포함)를 모두 버린 채
- WebP 3종으로 만든다: 원본(긴 변 2048px 이하), 화면용(960px), 썸네일(320px).
지각 해시(dHash 64비트)도 계산해 비슷한 옷 중복 등록 의심에 쓴다(8일차).
"""
import io
import warnings
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

register_heif_opener()  # Pillow가 HEIC/HEIF를 읽게 한다 (아이폰 사진)
Image.MAX_IMAGE_PIXELS = 40_000_000  # 4천만 화소(약 7300x5500)보다 크면 압축 폭탄으로 보고 거부

SIZES = {"original": 2048, "display": 960, "thumb": 320}
QUALITY = {"original": 90, "display": 82, "thumb": 78}
ALLOWED_FORMATS = {"JPEG", "PNG", "HEIF", "WEBP", "MPO"}  # MPO: 일부 카메라의 JPEG 변형


class ImageUnreadable(ValueError):
    """이미지로 읽을 수 없거나, 허용하지 않는 형식이거나, 너무 큰 이미지."""


@dataclass(frozen=True)
class ProcessedImage:
    files: dict[str, bytes]  # original, display, thumb → WebP 바이트
    width: int               # 회전을 바로잡은 원본 크기
    height: int
    dhash: int               # 64비트 지각 해시 (signed bigint로 저장)


def _fit(img: Image.Image, longest: int) -> Image.Image:
    w, h = img.size
    scale = longest / max(w, h)
    if scale >= 1:
        return img.copy()
    return img.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.Resampling.LANCZOS)


def dhash64(img: Image.Image) -> int:
    """가로 차이 해시. 크기·압축이 달라도 같은 사진이면 해밍 거리가 작다."""
    g = img.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    px = g.tobytes()  # 8비트 회색조 72화소 (Pillow 버전과 무관)
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | (px[row * 9 + col] > px[row * 9 + col + 1])
    return bits - (1 << 64) if bits >= 1 << 63 else bits  # PostgreSQL bigint 범위로


def process(data: bytes) -> ProcessedImage:
    try:
        with warnings.catch_warnings():
            # 한도를 넘는 크기는 Pillow가 경고만 하므로 오류로 바꿔 거부한다
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as im:
                if im.format not in ALLOWED_FORMATS:
                    raise ImageUnreadable(f"형식 {im.format}")
                im.load()
                img = ImageOps.exif_transpose(im)  # 회전 정보 반영 (새 이미지에는 EXIF를 붙이지 않는다)
    except (UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning, OSError,
            SyntaxError, ValueError) as e:
        if isinstance(e, ImageUnreadable):
            raise
        raise ImageUnreadable(str(e)) from e

    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    img = img.convert("RGBA" if has_alpha else "RGB")
    files = {}
    for name, longest in SIZES.items():
        out = io.BytesIO()
        _fit(img, longest).save(out, "WEBP", quality=QUALITY[name], method=4)  # exif 인자를 주지 않아 메타데이터 없음
        files[name] = out.getvalue()
    return ProcessedImage(files, img.width, img.height, dhash64(img))
