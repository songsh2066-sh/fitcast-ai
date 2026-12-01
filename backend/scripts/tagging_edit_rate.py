"""자동 태깅 수정률 (PRD v1.4 지표, 목표 20% 이하).

수정률 = 저장할 때 사용자가 고친 속성 수 ÷ AI가 채운 속성 수.
저장 기록(items/{user_id}/{item_id}/meta.json)에서 AI 분석을 거친 아이템만 센다(직접 입력한 아이템은 제외).

실행 (backend 폴더):  .venv\\Scripts\\python -m scripts.tagging_edit_rate
"""
import json
from collections import Counter
from pathlib import Path

from app.config import get_settings

# AI가 채워 주는 속성 (ItemAttributes). 보온 지수는 계산값이라 세지 않는다.
TRACKED = ("name", "category", "subcategory", "color_primary", "color_secondary", "thickness", "seasons", "styles",
           "material", "waterproof", "windproof")


def edit_rate(storage_dir: Path) -> dict:
    items, edited, by_field = 0, 0, Counter()
    for meta in sorted(storage_dir.glob("items/*/*/meta.json")):
        record = json.loads(meta.read_text(encoding="utf-8"))
        if not record.get("ai_confidence"):
            continue
        fields = [f for f in record.get("edited_fields", []) if f in TRACKED]
        items += 1
        edited += len(fields)
        by_field.update(fields)
    total = items * len(TRACKED)
    return {"items": items, "edited": edited, "total": total, "rate": edited / total if total else None,
            "by_field": dict(by_field.most_common())}


def main() -> None:
    r = edit_rate(Path(get_settings().storage_dir))
    if not r["items"]:
        print("AI 분석을 거쳐 저장한 아이템이 아직 없습니다.")
        return
    print(f"아이템 {r['items']}개, 고친 속성 {r['edited']} / {r['total']}"
          f" → 수정률 {r['rate'] * 100:.1f}% (목표 20% 이하)")
    for field, n in r["by_field"].items():
        print(f"  {field}: {n}번")


if __name__ == "__main__":
    main()
