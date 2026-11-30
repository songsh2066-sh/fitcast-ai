"""평가용 옷 사진의 출처 목록(data/credits.csv)을 만든다.

data/photos/<종류>/ 폴더의 사진을 훑어, Unsplash·Pexels가 붙인 원래 파일 이름에서 사진 주소와 작가를 뽑는다.
- Unsplash: <작가>-<사진ID>-unsplash.jpg  → https://unsplash.com/photos/<사진ID>
- Pexels:   pexels-<작가>-<사진번호>.jpg   → https://www.pexels.com/photo/<사진번호>/
- 그 밖의 이름은 직접 찍은 사진(author=self)으로 적는다.
이미 credits.csv에 있는 줄(직접 고친 내용)은 그대로 두고, 새 사진만 덧붙인다.

사용법 (backend 폴더에서): python -m scripts.build_credits
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "data"
PHOTOS = ROOT / "photos"
CREDITS = ROOT / "credits.csv"
CATEGORIES = ("outer", "top", "bottom", "dress", "shoes", "accessory")  # 계약의 Category 값과 같다
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic"}
FIELDS = ["file", "source_url", "author", "license", "category", "note"]

UNSPLASH = re.compile(r"^(?P<author>.+)-(?P<id>[A-Za-z0-9_-]{11})-unsplash$")
PEXELS = re.compile(r"^pexels-(?P<author>.+?)-(?P<id>\d+)$")


def describe(path: Path) -> dict:
    stem = path.stem
    if m := UNSPLASH.match(stem):
        return {"source_url": f"https://unsplash.com/photos/{m['id']}", "author": m["author"].replace("-", " "),
                "license": "Unsplash License"}
    if m := PEXELS.match(stem):
        return {"source_url": f"https://www.pexels.com/photo/{m['id']}/", "author": m["author"].replace("-", " "),
                "license": "Pexels License"}
    return {"source_url": "", "author": "self", "license": "직접 촬영"}


def main() -> int:
    rows: dict[str, dict] = {}
    if CREDITS.exists():
        with CREDITS.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("file"):
                    rows[r["file"]] = r
    added, missing_folder = 0, []
    for cat in CATEGORIES:
        folder = PHOTOS / cat
        if not folder.is_dir():
            missing_folder.append(cat)
            continue
        for p in sorted(folder.iterdir()):
            if p.suffix.lower() not in IMAGE_EXT:
                continue
            key = f"{cat}/{p.name}"
            if key not in rows:
                rows[key] = {"file": key, "category": cat, "note": "", **describe(p)}
                added += 1
    loose = [p.name for p in PHOTOS.glob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXT]
    with CREDITS.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for k in sorted(rows):
            w.writerow(rows[k])
    counts = {c: sum(1 for r in rows.values() if r.get("category") == c) for c in CATEGORIES}
    print(f"출처 목록: {len(rows)}장 (새로 추가 {added}장) → {CREDITS}")
    print("종류별: " + ", ".join(f"{c} {n}" for c, n in counts.items()))
    if loose:
        print(f"종류 폴더에 넣지 않은 사진 {len(loose)}장: {', '.join(loose[:5])}")
    if missing_folder:
        print(f"없는 폴더: {', '.join(missing_folder)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
