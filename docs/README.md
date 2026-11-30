# docs

| 문서 | 위치 | 버전 |
| --- | --- | --- |
| 제품 요구사항 정의서 (PRD) | [`prd/FitCast_AI_PRD_v1.4.md`](prd/FitCast_AI_PRD_v1.4.md) | v1.4 (2026-11-30) |
| API 명세 (OpenAPI 3.1) | [`api/openapi.yaml`](api/openapi.yaml) | 1.1.0, 엔드포인트 51개 |
| DB 관계도 | [`db/`](db/) | 스키마 v1.0, 테이블 17개 |
| 화면 설계 (와이어프레임) | [`wireframe/`](wireframe/) | v1.0, MVP 화면 14개 |

- PRD 안의 그림(다이어그램) 자리는 내보내기에서 글자 자리표시로 바뀌었다.
- 와이어프레임 원본은 `wireframe/wf/index.html`을 브라우저로 열면 보인다. `wireframe/png/`는 문서용으로 줄인 그림이다. 글꼴 Pretendard는 OFL 라이선스(`wireframe/wf/fonts/`).
- OpenAPI 문서 다시 만들기: `cd backend && python -m scripts.export_openapi ../docs/api` (계약 코드 `backend/contract/`에서 openapi.json·openapi.yaml을 만든다)
