# 태깅 정확도 평가 (7일차)

PRD v1.4 통과 기준: **평가 사진 50장 이상에서 대분류(카테고리) 정확도 90% 이상**. 함께 Haiku 5.5와 Sonnet 5.5를 비교하고, 'Haiku 먼저, 신뢰도 낮으면 Sonnet 재분석' 규칙의 기준값을 정한다.

| 파일 | 내용 |
| --- | --- |
| `labels.csv` | 정답 53장. 대분류, 세부 종류(허용 대안), 대표 색(허용 값), 얼굴을 잘라 낼 위쪽 비율 |
| `results_{시각}.jsonl` | 사진·모델별 원자료 (답, 신뢰도, 토큰, 비용, 시간) |
| `report_{시각}.md` | 스크립트가 만든 요약 |
| `report.md` | 결과 해석과 결정 (최종본) |

## 실행

```powershell
cd backend
.venv\Scripts\python -m scripts.eval_tagging --limit 3    # 3장만 시험 (약 1센트)
.venv\Scripts\python -m scripts.eval_tagging              # 53장 × 2모델 (약 0.5달러)
.venv\Scripts\python -m scripts.eval_tagging --report-only ..\eval\tagging\results_20261201_150000.jsonl
```

- 사진은 `data/photos/{종류}/`에 있어야 한다(저장소에는 올리지 않음, 출처는 `data/credits.csv`).
- 서비스와 같은 프롬프트·구조화 출력(JSON 스키마)·960px WebP 변환을 쓴다. 얼굴이 나온 사진 4장은 위쪽을 잘라 낸 뒤 보낸다.
- 정답 판정: 대분류는 정확히 일치, 세부 종류와 대표 색은 `labels.csv`의 허용 값 안이면 정답(예: 카멜 코트의 색은 beige·brown 모두 정답).
