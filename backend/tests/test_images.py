"""사진 변환 단위 테스트 (WebP 3종, 회전, EXIF 제거, HEIC, 잘못된 파일)."""
import io

import pillow_heif
import pytest
from PIL import Image

from app.images import ImageUnreadable, dhash64, process


def make_jpeg(w=3000, h=2000, orientation=None, gps=False) -> bytes:
    img = Image.new("RGB", (w, h), (40, 70, 150))
    img.paste((230, 220, 200), (0, 0, w // 2, h // 3))  # 방향을 알 수 있게 왼쪽 위만 밝게
    exif = Image.Exif()
    if orientation:
        exif[0x0112] = orientation
    if gps:
        exif[0x8825] = {1: "N", 2: (37.0, 33.0, 0.0), 3: "E", 4: (126.0, 54.0, 0.0)}  # 서울 근처 좌표
    exif[0x010F] = "TestCam"
    out = io.BytesIO()
    img.save(out, "JPEG", exif=exif, quality=90)
    return out.getvalue()


def open_webp(data: bytes) -> Image.Image:
    im = Image.open(io.BytesIO(data))
    assert im.format == "WEBP"
    return im


def test_three_webp_sizes_and_no_exif():
    r = process(make_jpeg(gps=True))
    assert set(r.files) == {"original", "display", "thumb"}
    sizes = {k: open_webp(v).size for k, v in r.files.items()}
    assert sizes == {"original": (2048, 1365), "display": (960, 640), "thumb": (320, 213)}
    for v in r.files.values():
        im = open_webp(v)
        assert "exif" not in im.info and len(im.getexif()) == 0  # GPS 포함 EXIF가 모두 사라짐
    assert len(r.files["thumb"]) < len(r.files["display"]) < len(r.files["original"])


def test_orientation_is_applied():
    r = process(make_jpeg(orientation=6))  # 휴대폰을 세워 찍은 사진 (90도 회전 정보)
    assert (r.width, r.height) == (2000, 3000)
    assert open_webp(r.files["thumb"]).size == (213, 320)


def test_small_image_is_not_upscaled():
    r = process(make_jpeg(200, 100))
    assert open_webp(r.files["original"]).size == (200, 100)
    assert open_webp(r.files["thumb"]).size == (200, 100)


def test_png_alpha_kept():
    img = Image.new("RGBA", (800, 600), (0, 0, 0, 0))
    img.paste((200, 30, 30, 255), (100, 100, 700, 500))
    out = io.BytesIO()
    img.save(out, "PNG")
    r = process(out.getvalue())
    assert open_webp(r.files["display"]).mode == "RGBA"


def test_heic_is_read():
    img = Image.new("RGB", (1200, 900), (90, 120, 60))
    heif = pillow_heif.from_pillow(img)
    out = io.BytesIO()
    heif.save(out, quality=80)
    r = process(out.getvalue())
    assert (r.width, r.height) == (1200, 900)


@pytest.mark.parametrize("data", [b"", b"not an image at all", b"%PDF-1.7 fake"])
def test_garbage_rejected(data):
    with pytest.raises(ImageUnreadable):
        process(data)


def test_gif_rejected():
    out = io.BytesIO()
    Image.new("RGB", (10, 10)).save(out, "GIF")
    with pytest.raises(ImageUnreadable):
        process(out.getvalue())


def test_decompression_bomb_rejected():
    out = io.BytesIO()
    Image.new("L", (8000, 6000)).save(out, "PNG")  # 4800만 화소 (파일은 작지만 펼치면 큼)
    with pytest.raises(ImageUnreadable):
        process(out.getvalue())


def test_dhash_stable_across_sizes():
    a = Image.open(io.BytesIO(make_jpeg()))
    b = a.resize((600, 400))
    distance = bin((dhash64(a) ^ dhash64(b)) & (2**64 - 1)).count("1")
    assert distance <= 4
    assert -(2**63) <= dhash64(a) < 2**63
