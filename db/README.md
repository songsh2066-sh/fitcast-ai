# db

- `schema.sql`: DB 스키마 v1.0 (1일차). 테이블 17개, 뷰 1개, 세부 종류 31종 시드. PostgreSQL 16 이상.
- 적용: `docker compose up -d db`(처음 시작할 때 자동 적용) 또는 `cd backend && python -m scripts.apply_schema`.
- 설명 문서: DB 설계서 v1.1, 관계도는 `docs/db/`.

## 앞으로 바뀔 것

- 20일차(대표 기능): AI 모델 선택(FR-FIT-01)과 착장 그림 저장을 위한 열·테이블 추가. 이때부터 변경은 `db/migrations/`에 번호 붙인 SQL로 쌓는다.
- 26일차: 웹 푸시(FR-NTF-01)가 범위에서 빠져 `push_subscriptions` 테이블을 쓸지 정리한다.
