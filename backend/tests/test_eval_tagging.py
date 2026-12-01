"""태깅 평가 스크립트가 끝까지 돌아 리포트를 만드는지 (가짜 모델 응답, 사진은 임시로 만든다)."""
import argparse
import csv

import httpx

from app.ai.client import AnthropicClient
from app.config import Settings
from scripts import eval_tagging
from tests.test_images import make_jpeg
from tests.test_tagging import CONF_HIGH, FakeApi, tool_input


def test_eval_runs_and_writes_report(tmp_path, monkeypatch):
    photos, out = tmp_path / "photos", tmp_path / "out"
    (photos / "outer").mkdir(parents=True)
    (photos / "top").mkdir()
    out.mkdir()
    rows = [("outer/a.jpg", "outer", "wool_coat", "", "navy", "0.3"), ("top/b.jpg", "top", "knit", "", "navy", "0"),
            ("top/c.jpg", "top", "shirt", "long_sleeve_tee", "white|ivory", "0")]
    with (tmp_path / "labels.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "category", "subcategory", "subcategory_ok", "color_ok", "crop_top", "note"])
        for r in rows:
            w.writerow([*r, ""])
            (photos / r[0]).write_bytes(make_jpeg(900, 1200))

    low = dict(CONF_HIGH, subcategory=0.5)
    api = FakeApi({"claude-haiku-5-5": tool_input(subcategory="jacket", confidence=low),
                   "claude-sonnet-5-5": tool_input()})
    settings = Settings(_env_file=None, anthropic_api_key="sk-ant-test")
    monkeypatch.setattr(eval_tagging, "get_settings", lambda: settings)
    monkeypatch.setattr(eval_tagging, "AnthropicClient",
                        lambda s: AnthropicClient(s, transport=httpx.MockTransport(api)))
    monkeypatch.setattr("app.items.tagging.get_settings", lambda: settings)

    args = argparse.Namespace(photos=photos, labels=tmp_path / "labels.csv", out=out, models="both", limit=0,
                              workers=2, report_only=None)
    results = eval_tagging.run(args)
    assert len(results.read_text(encoding="utf-8").splitlines()) == 6  # 3장 × 2모델
    text = eval_tagging.report(results, args.labels).read_text(encoding="utf-8")
    assert "## 모델별 결과" in text and "## 재분석 기준별 결과" in text
    assert "| 대분류 정확도 (기준 90%) | 33.3% (1/3) | 33.3% (1/3) |" in text  # 모두 outer로 답함
    assert "| 0.7 | 100.0% (3/3) |" in text  # 세부 종류 신뢰도 0.5 → 모두 재분석
