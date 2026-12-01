# FitCast AI

> 추위를 타는 사람을 위한, 내 체감에 맞춰 배우는 날씨 코디

오늘 날씨와 내 옷장을 근거로 입을 옷을 골라 주는 대화형 AI 스타일리스트입니다. 같은 기온에도 사람마다 느끼는 추위가 다르다는 점에서 출발해, 착용 피드백으로 개인의 체감 온도를 배우고 추천 이유를 숫자로 설명합니다.

**상태: 개발 중 (9 / 30일차, MVP 목표 2027-01-04)** · 기획·설계 문서는 [`docs/`](docs/)에 있습니다.

## 주요 기능 (계획)

| 기능 | 설명 | 단계 |
| --- | --- | --- |
| 사진으로 옷장 등록 | 사진을 올리면 종류·색·두께·보온 지수를 자동으로 붙인다 | MVP |
| 오늘의 코디 | 외출 시간대의 최저 체감 온도와 내 체감 보정값으로 코디를 고른다 | MVP |
| AI 스타일리스트 대화 | 상황을 말하면 옷장 안에서만 코디를 제안하고, 진행 단계와 근거 수치를 보여 준다 | MVP |
| 날씨 착장 미리보기 | 고른 코디를 AI 모델에게 입혀 오늘 날씨 배경으로 보여 준다 ('AI 생성' 표시) | 대표 기능 |
| 체감 학습 | "추웠다·더웠다" 피드백으로 보정값을 바꾸고 "바람 부는 날 더 추위를 탐" 같은 조건을 기억한다 | v1.1 |
| 옷장 갭 분석·쇼핑 | 예보 기준으로 부족한 옷을 찾고 상품을 추천한다 | v2 |

## 구조

```
frontend/   Next.js 16 (App Router, TypeScript) — /api/* 요청을 백엔드로 넘긴다
backend/    FastAPI + (12일차부터) LangGraph 에이전트
  app/        구현
  contract/   API 계약 (2일차, 엔드포인트 51개). docs/api/openapi.yaml의 원본
  scripts/    DB 스키마 적용 등
db/         PostgreSQL 16 스키마 (테이블 17개)
docs/       PRD, API 명세(OpenAPI), DB 관계도, 화면 설계(와이어프레임)
eval/       평가 스크립트와 리포트 (태깅·추천·착장·개인화)
data/       사진 출처 기록 (사진 자체는 커밋하지 않음)
```

## 로컬 실행

필요한 것: Python 3.12 이상, Node.js 22, Docker(또는 PostgreSQL 16).

```bash
# 1) DB 시작 (처음 시작할 때 db/schema.sql이 자동 적용된다)
docker compose up -d db

# 2) 백엔드
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python -m scripts.apply_schema      # Docker 없이 직접 만든 DB라면 스키마 적용
uvicorn app.main:app --reload --reload-dir app --reload-dir contract --port 8001   # http://localhost:8001/docs

# 3) 프론트엔드 (새 터미널)
cd frontend
cp .env.example .env.local
npm install
npm run dev                          # http://localhost:3000
```

첫 화면의 '연결 상태'에서 프론트엔드, 백엔드, DB가 모두 초록색이면 준비가 끝난 것입니다. PC를 다시 켰다면 Docker Desktop → `docker compose up -d db` → 백엔드 → 프론트엔드 순서로 켭니다. DB가 꺼져 있으면 백엔드가 5초 안에 `DB_UNAVAILABLE`(503)로 알려 줍니다.

포트: 프론트엔드 3000, 백엔드 8001, DB 5433. 다른 프로젝트가 흔히 쓰는 8000·5432와 겹치지 않게 골랐습니다. 바꾸려면 `docker-compose.yml`, `backend/.env`의 `DATABASE_URL`, `frontend/.env.local`의 `BACKEND_URL`을 함께 고칩니다.

### 로그인 (카카오·구글)

`backend/.env`의 로그인 키가 비어 있으면 로컬에서는 **개발용 가짜 로그인**으로 동작합니다(버튼을 누르면 '테스트 카카오 1' 같은 사용자로 바로 로그인). 실제 카카오·구글 로그인을 쓰려면 각 개발자 콘솔에서 앱을 등록하고 키를 `.env`에 넣습니다.

| 항목 | 카카오 (Kakao Developers) | 구글 (Google Cloud Console) |
| --- | --- | --- |
| 서비스 주소 | `http://localhost:3000` | `http://localhost:3000` |
| Redirect URI | `http://localhost:3000/api/auth/kakao/callback` | `http://localhost:3000/api/auth/google/callback` |
| 받는 정보 | 닉네임 | `openid profile` (이메일은 받지 않음) |
| `.env`에 넣을 값 | `KAKAO_CLIENT_ID`(REST API 키), `KAKAO_CLIENT_SECRET` | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` |

세션은 HttpOnly 쿠키(`fc_session`, 30일)이고 DB에는 토큰의 SHA-256 해시만 저장합니다. 상태를 바꾸는 요청은 Origin 헤더를 검사합니다.

### 사진 저장

옷 사진은 `backend/var/storage`에 저장됩니다(GitHub에는 올라가지 않음). 브라우저는 서버가 발급한 서명 URL(업로드 15분, 보기 1시간)로만 사진을 올리고 봅니다. 서버는 받은 사진(JPEG, PNG, HEIC, WebP, 장당 10MB, 한 번에 10장)을 검사하고 회전을 바로잡은 뒤, EXIF(촬영 위치 포함)를 지운 WebP 원본(2048px)·화면용(960px)·썸네일(320px)을 만듭니다. 저장하지 않은 업로드는 `python -m scripts.cleanup_uploads`로 24시간 뒤 지웁니다.

### 사진 자동 태깅

사진을 올리면 바로 `POST /api/items/analyze`로 옷 정보를 읽습니다. Claude Haiku 5.5가 먼저 보고, 종류의 신뢰도가 0.7보다 낮으면 Claude Sonnet 5.5가 한 번 더 봅니다. 답은 구조화 출력(JSON 스키마, 정해진 값 목록)으로 받아 목록 밖의 값이 나오지 않게 하고, 신뢰도 0.7 미만 속성은 '확인 필요'로 표시합니다. 호출마다 토큰과 비용을 `llm_usage`에 남기며, 이번 달 비용이 상한(`MONTHLY_BUDGET_USD`)에 닿으면 AI 기능을 멈춥니다.

`backend/.env`에 `ANTHROPIC_API_KEY`가 없으면 로컬에서는 항상 같은 답을 주는 가짜 태깅으로 화면 흐름만 확인할 수 있습니다. 계정에 묶인 키(`sk-ant-usr-`로 시작)는 `ANTHROPIC_WORKSPACE_ID`도 함께 넣어야 합니다.

정확도는 평가 사진 53장으로 잽니다([`eval/tagging/`](eval/tagging/)).

### 옷 저장

AI가 읽은 결과는 확인 화면에서 한 장씩 고쳐 `POST /api/items`로 저장합니다. 아이템 ID는 화면이 만들어서, 응답을 못 받고 다시 보내도 두 번 저장되지 않습니다. 저장하면 사진을 `items/` 폴더로 옮기고, 받은 원본(EXIF 포함)은 내용을 비웁니다. 사용자가 고친 속성은 저장 기록에 남겨 **자동 태깅 수정률**(목표 20% 이하)을 `python -m scripts.tagging_edit_rate`로 계산합니다.

### 옷장

`/closet`에서 종류 탭, 계절·색 필터(여러 개면 하나라도 맞으면), 이름 검색, 정렬(최근 등록·착용 많은·적은 순)을 조합해 봅니다. 상세 화면에서 속성을 고치면 바뀐 칸만 보내고, 보온 지수를 직접 정하지 않았으면 세부 종류와 두께에 맞춰 다시 계산합니다. 삭제한 옷은 30일 동안 '삭제한 옷'에서 복구할 수 있고, 그 뒤에는 `python -m scripts.purge_deleted_items`가 사진까지 지웁니다.

| 명령 | 하는 일 |
| --- | --- |
| `docker compose up -d db` | PostgreSQL 컨테이너를 백그라운드로 시작한다 |
| `python -m venv .venv` | 이 프로젝트 전용 파이썬 가상 환경을 만든다 |
| `pip install -r requirements.txt` | 백엔드 라이브러리를 설치한다 |
| `python -m scripts.apply_schema` | DB에 테이블을 만든다 (이미 있으면 건너뜀) |
| `python -m scripts.cleanup_uploads` | 저장하지 않은 지 24시간 지난 사진 업로드를 지운다 |
| `uvicorn app.main:app --reload --reload-dir app --reload-dir contract --port 8001` | 백엔드 서버를 8001번 포트로 켜고, `app`·`contract`의 코드를 고치면 자동으로 다시 시작한다 |
| `npm install` / `npm run dev` | 프론트엔드 패키지 설치 / 개발 서버 실행 |
| `python -m scripts.eval_tagging` | 평가 사진으로 Haiku·Sonnet 태깅 정확도와 비용을 재고 리포트를 만든다 |
| `python -m scripts.purge_deleted_items` | 삭제한 지 30일 지난 옷을 DB와 사진에서 완전히 지운다 (`--dry-run`: 대상만 보기) |
| `python -m scripts.tagging_edit_rate` | 저장한 옷에서 사용자가 AI 결과를 고친 비율(자동 태깅 수정률)을 계산한다 |

## 테스트

```bash
cd backend && ruff check . && pytest -q     # 형식 검사와 테스트 (DB가 없으면 DB 테스트는 건너뜀)
cd frontend && npm run lint && npm run build
```

GitHub Actions(`.github/workflows/ci.yml`)가 푸시할 때마다 같은 검사를 PostgreSQL 16과 함께 실행합니다.

## 기술 선택

| 영역 | 선택 | 이유 |
| --- | --- | --- |
| 프론트엔드 | Next.js | 모바일 퍼스트 반응형 웹, 스트리밍 UI |
| 백엔드 | FastAPI | 타입 기반 계약(Pydantic)과 OpenAPI 자동 생성 |
| 에이전트 | LangGraph | 도구 호출 후 서버 검증(옷장에 없는 옷 거부, 보온 규칙) 단계를 그래프로 고정 |
| 대화 모델 | Claude Opus 5.5 | 추천 근거 설명 품질 |
| 사진 태깅 | Claude Haiku 5.5 (+ 불확실한 사진만 Sonnet 5.5) | 비용과 속도 |
| 날씨 | 기상청 단기예보 | 무료, 국내 격자 예보 |
| 착장 그림 | CatVTON (Colab에서 미리 생성) | 실시간 생성 비용 없음 |

비밀 값(API 키 등)은 서버 환경 변수에만 두며 저장소에 넣지 않습니다. 월 AI 비용 상한은 30달러입니다.

## 데이터와 고지

- 옷 사진은 Unsplash·Pexels 무료 사진과 직접 찍은 사진만 쓰며, 출처는 [`data/credits.csv`](data/credits.csv)에 적습니다.
- AI 모델과 착장 그림은 AI로 생성한 것이며 실존 인물이 아닙니다. 화면과 파일에 'AI 생성'을 표시합니다.
- 라이선스는 공개 데모 전에 정합니다(CatVTON 등 사용 모델의 라이선스 확인 포함).
