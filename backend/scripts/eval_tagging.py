"""태깅 정확도 평가 (7일차, PRD v1.4: 평가 사진 50장 카테고리 정확도 90% 이상).

평가 사진(data/photos)과 정답(eval/tagging/labels.csv)으로 Haiku 5.5와 Sonnet 5.5를 각각 돌려 비교하고,
'Haiku 먼저, 신뢰도 낮으면 Sonnet 재분석' 규칙을 기준값별로 계산해 재분석 기준을 정한다.
서비스(app/items/tagging.py)와 같은 프롬프트·도구·사진 변환(960px WebP)을 쓴다.

실행 (backend 폴더, .env에 ANTHROPIC_API_KEY 필요. 53장 × 2모델 약 $0.4~0.6):
  .venv\\Scripts\\python -m scripts.eval_tagging              # 전체
  .venv\\Scripts\\python -m scripts.eval_tagging --limit 3    # 3장만 시험
  .venv\\Scripts\\python -m scripts.eval_tagging --report-only ..\\eval\\tagging\\results_20261201_150000.jsonl

결과: eval/tagging/results_{시각}.jsonl (사진·모델별 원자료), eval/tagging/report_{시각}.md (요약)
"""
import argparse
import csv
import io
import json
import statistics
import sys
import time
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageOps

from app.ai.client import AiError, AnthropicClient
from app.ai.pricing import cost_usd
from app.config import get_settings
from app.images import process
from app.items.tagging import SUBCATEGORIES, Tagger, needs_review_of, should_review

ROOT = Path(__file__).resolve().parents[2]
RETRY_CODES = {"timeout", "network", "http_429", "http_500", "http_502", "http_503", "http_529"}
THRESHOLDS = [0.5, 0.6, 0.7, 0.8, 0.9]


def load_labels(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["sub_ok"] = {r["subcategory"], *filter(None, r["subcategory_ok"].split("|"))}
        r["color_list"] = [c for c in r["color_ok"].split("|") if c]
        r["color_ok"] = set(r["color_list"])
        r["crop_top"] = float(r["crop_top"] or 0)
    return rows


def prepare(photo: Path, crop_top: float) -> bytes:
    """평가용 사진 준비: 얼굴이 나온 사진은 위쪽을 잘라 내고, 서비스와 같은 960px WebP로 바꾼다."""
    old = Image.MAX_IMAGE_PIXELS
    try:
        Image.MAX_IMAGE_PIXELS = None  # 원본이 아주 큰 사진(1억 화소 이상)도 평가용으로는 줄여서 쓴다
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            img = Image.open(photo)
            img.draft("RGB", (3000, 3000))  # JPEG는 읽을 때부터 줄여서 메모리를 아낀다
            img = ImageOps.exif_transpose(img).convert("RGB")
    finally:
        Image.MAX_IMAGE_PIXELS = old
    if crop_top > 0:
        img = img.crop((0, int(img.height * crop_top), img.width, img.height))
    img.thumbnail((2400, 2400))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=92)
    return process(buf.getvalue()).files["display"]


def run_one(tagger: Tagger, model: str, label: dict, webp: bytes) -> dict:
    rec = {"file": label["file"], "model": model}
    for attempt in range(3):
        started = time.perf_counter()
        try:
            r = tagger.run_model(model, webp)
        except AiError as e:
            rec.update(ok=False, error=e.code, detail=e.detail[:200],
                       ms=int((time.perf_counter() - started) * 1000))
            if e.code in RETRY_CODES and attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            return rec
        u = r.call.usage
        rec.update(ok=True, error=None, ms=r.call.total_ms, input_tokens=u.input_tokens,
                   output_tokens=u.output_tokens, cost_usd=cost_usd(model, u), is_clothing=r.is_clothing,
                   multiple_items=r.multiple_items, attributes=r.attributes, confidence=r.confidence,
                   raw_category=r.raw.get("category"), raw_subcategory=r.raw.get("subcategory"))
        return rec
    return rec


def run(args) -> Path:
    settings = get_settings()
    if not settings.ai_enabled:
        sys.exit("backend/.env에 ANTHROPIC_API_KEY가 없습니다. (sk-ant-usr- 키면 ANTHROPIC_WORKSPACE_ID도 필요)")
    labels = load_labels(args.labels)[: args.limit or None]
    models = [settings.tagging_model, settings.tagging_review_model] if args.models == "both" else [args.models]
    print(f"평가 사진 {len(labels)}장, 모델 {', '.join(models)}")

    photos: dict[str, bytes] = {}
    for lb in labels:
        path = args.photos / lb["file"]
        if not path.exists():
            sys.exit(f"사진이 없습니다: {path}")
        photos[lb["file"]] = prepare(path, lb["crop_top"])
    print("사진 준비 완료 (960px WebP)")

    tagger = Tagger(AnthropicClient(settings))
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = args.out / f"results_{stamp}.jsonl"
    jobs = [(m, lb) for lb in labels for m in models]
    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool, out.open("w", encoding="utf-8") as f:
        futures = {pool.submit(run_one, tagger, m, lb, photos[lb["file"]]): (m, lb) for m, lb in jobs}
        for fut in as_completed(futures):
            rec = fut.result()
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            done += 1
            state = "OK " if rec["ok"] else f"실패({rec['error']})"
            pred = rec.get("attributes", {}).get("subcategory", "-") if rec["ok"] else "-"
            print(f"[{done:3}/{len(jobs)}] {rec['model']:<18} {state} {rec.get('ms', 0) / 1000:5.1f}s "
                  f"{rec['file']} → {pred}")
    print(f"원자료: {out}")
    return out


# --- 리포트 -----------------------------------------------------------------------
def pct(n: int, d: int) -> str:
    return f"{n / d * 100:.1f}% ({n}/{d})" if d else "-"


def p95(values: list[int]) -> int:
    if not values:
        return 0
    s = sorted(values)
    return s[min(len(s) - 1, int(round(0.95 * (len(s) - 1))))]


def judge(rec: dict, lb: dict) -> dict:
    """평가 사진은 모두 옷이므로 '옷 아님'이라고 답하면 서비스에서는 결과가 없다 → 모든 항목을 오답으로 센다."""
    if not rec["is_clothing"]:
        return {"category": False, "subcategory": False, "color": False}
    a = rec["attributes"]
    return {"category": a["category"] == lb["category"], "subcategory": a["subcategory"] in lb["sub_ok"],
            "color": a["color_primary"] in lb["color_ok"]}


def model_stats(recs: list[dict], labels: dict[str, dict]) -> dict:
    ok = [r for r in recs if r["ok"]]
    j = [judge(r, labels[r["file"]]) for r in ok]
    n = len(ok)
    conf_hi = [(r, jj) for r, jj in zip(ok, j, strict=True)
               if min(r["confidence"]["category"], r["confidence"]["subcategory"]) >= 0.7]
    conf_lo = [(r, jj) for r, jj in zip(ok, j, strict=True)
               if min(r["confidence"]["category"], r["confidence"]["subcategory"]) < 0.7]
    flags = [len(needs_review_of(r["is_clothing"], r["confidence"])) for r in ok]
    return {
        "n": len(recs), "errors": len(recs) - n,
        "category": sum(x["category"] for x in j), "subcategory": sum(x["subcategory"] for x in j),
        "color": sum(x["color"] for x in j), "ok": n,
        "not_clothing": sum(not r["is_clothing"] for r in ok), "multiple": sum(r["multiple_items"] for r in ok),
        "p50": int(statistics.median([r["ms"] for r in ok])) if ok else 0, "p95": p95([r["ms"] for r in ok]),
        "in_tok": statistics.mean([r["input_tokens"] for r in ok]) if ok else 0,
        "out_tok": statistics.mean([r["output_tokens"] for r in ok]) if ok else 0,
        "cost": sum(r.get("cost_usd", 0) for r in ok),
        "hi": (sum(jj["subcategory"] for _, jj in conf_hi), len(conf_hi)),
        "lo": (sum(jj["subcategory"] for _, jj in conf_lo), len(conf_lo)),
        "flags": statistics.mean(flags) if flags else 0,
    }


def cascade(first: dict[str, dict], second: dict[str, dict], labels: dict[str, dict], t: float) -> dict:
    files = [f for f in labels if f in first and first[f]["ok"]]
    res = {"category": 0, "subcategory": 0, "color": 0, "reviewed": 0, "cost": 0.0, "ms": []}
    for f in files:
        a = first[f]
        use, ms, cost = a, a["ms"], a["cost_usd"]
        if should_review(a["is_clothing"], a["confidence"], t):
            res["reviewed"] += 1
            b = second.get(f)
            if b and b["ok"]:
                use, ms, cost = b, ms + b["ms"], cost + b["cost_usd"]
        jj = judge(use, labels[f])
        for k in ("category", "subcategory", "color"):
            res[k] += jj[k]
        res["cost"] += cost
        res["ms"].append(ms)
    res["n"] = len(files)
    return res


def report(results: Path, labels_path: Path) -> Path:
    labels = {lb["file"]: lb for lb in load_labels(labels_path)}
    recs = [json.loads(line) for line in results.read_text(encoding="utf-8").splitlines() if line.strip()]
    s = get_settings()
    models = [m for m in (s.tagging_model, s.tagging_review_model) if any(r["model"] == m for r in recs)]
    models += sorted({r["model"] for r in recs} - set(models))
    by_model = {m: {r["file"]: r for r in recs if r["model"] == m} for m in models}
    stats = {m: model_stats(list(by_model[m].values()), labels) for m in models}

    L = [f"# 태깅 평가 리포트 ({results.stem.replace('results_', '')})", "",
         f"- 원자료: `{results.name}` / 정답: `{labels_path.name}` (사진 {len(labels)}장)",
         "- 사진: Unsplash 무료 사진(출처 data/credits.csv). 얼굴이 나온 사진은 위쪽을 잘라 냈다.",
         f"- 조건: 서비스와 같은 프롬프트·구조화 출력(JSON 스키마)·960px WebP, effort {s.tagging_effort}",
         "- 정답 기준: 대분류는 정확히 일치, 세부 종류와 대표 색은 labels.csv의 허용 값 안이면 정답."
         " '옷 아님'이라고 답하면 서비스에서 결과가 없으므로 모든 항목 오답", "",
         "## 모델별 결과", "",
         "| 항목 | " + " | ".join(models) + " |", "| --- |" + " --- |" * len(models)]

    def row(name, fn):
        L.append(f"| {name} | " + " | ".join(fn(stats[m]) for m in models) + " |")

    row("대분류 정확도 (기준 90%)", lambda x: pct(x["category"], x["ok"]))
    row("세부 종류 정확도", lambda x: pct(x["subcategory"], x["ok"]))
    row("대표 색 정확도", lambda x: pct(x["color"], x["ok"]))
    row("호출 실패", lambda x: str(x["errors"]))
    row("옷 아님으로 판단", lambda x: str(x["not_clothing"]))
    row("여러 벌로 판단", lambda x: str(x["multiple"]))
    row("응답 시간 p50 / p95", lambda x: f"{x['p50'] / 1000:.1f}s / {x['p95'] / 1000:.1f}s")
    row("평균 토큰 (입력 / 출력)", lambda x: f"{x['in_tok']:.0f} / {x['out_tok']:.0f}")
    row("비용 합계 / 장당", lambda x: f"${x['cost']:.4f} / ${x['cost'] / max(x['ok'], 1):.5f}")
    row("종류 신뢰도 ≥0.7일 때 세부 종류 정확도", lambda x: pct(*x["hi"]))
    row("종류 신뢰도 <0.7일 때 세부 종류 정확도", lambda x: pct(*x["lo"]))
    row("장당 '확인 필요' 속성 수", lambda x: f"{x['flags']:.1f}")

    if len(models) >= 2:
        first, second = by_model[models[0]], by_model[models[1]]
        L += ["", f"## 재분석 기준별 결과 ({models[0]} 먼저, 종류 신뢰도가 기준보다 낮거나 '옷 아님'이면 {models[1]})",
              "",
              "| 기준 | 재분석 비율 | 대분류 | 세부 종류 | 대표 색 | 장당 비용 | 시간 p95 |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
        for t in THRESHOLDS:
            c = cascade(first, second, labels, t)
            L.append(f"| {t:.1f} | {pct(c['reviewed'], c['n'])} | {pct(c['category'], c['n'])} | "
                     f"{pct(c['subcategory'], c['n'])} | {pct(c['color'], c['n'])} | "
                     f"${c['cost'] / max(c['n'], 1):.5f} | {p95(c['ms']) / 1000:.1f}s |")

    L += ["", "## 틀린 사진", "", "| 사진 | 정답 | " + " | ".join(models) + " |",
          "| --- | --- |" + " --- |" * len(models)]
    for f, lb in labels.items():
        cells, wrong = [], False
        for m in models:
            r = by_model[m].get(f)
            if not r or not r["ok"]:
                cells.append(f"실패 {r['error'] if r else '없음'}")
                wrong = True
                continue
            jj, a, c = judge(r, lb), r["attributes"], r["confidence"]
            mark = ("" if all(jj.values()) else " ✗") + ("" if r["is_clothing"] else " 옷아님")
            wrong |= not all(jj.values())
            cells.append(f"{a['category']}/{a['subcategory']}/{a['color_primary']} "
                         f"(종류 {min(c['category'], c['subcategory']):.2f}){mark}")
        if wrong:
            L.append(f"| {f} | {lb['category']}/{lb['subcategory']}/{lb['color_list'][0] if lb['color_list'] else '-'} "
                     f"| " + " | ".join(cells) + " |")
    L += ["", f"세부 종류 코드는 {len(SUBCATEGORIES)}개(db/schema.sql clothing_subcategories)."]
    out = results.with_name(results.name.replace("results_", "report_").replace(".jsonl", ".md"))
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"리포트: {out}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="태깅 정확도 평가")
    ap.add_argument("--photos", type=Path, default=ROOT / "data" / "photos")
    ap.add_argument("--labels", type=Path, default=ROOT / "eval" / "tagging" / "labels.csv")
    ap.add_argument("--out", type=Path, default=ROOT / "eval" / "tagging")
    ap.add_argument("--models", default="both", help="both 또는 모델 ID 하나")
    ap.add_argument("--limit", type=int, default=0, help="앞에서부터 N장만 (시험용)")
    ap.add_argument("--workers", type=int, default=4, help="동시 호출 수")
    ap.add_argument("--report-only", type=Path, help="이미 만든 results_*.jsonl로 리포트만 다시 만든다")
    args = ap.parse_args()
    results = args.report_only or run(args)
    report(results, args.labels)


if __name__ == "__main__":
    main()
