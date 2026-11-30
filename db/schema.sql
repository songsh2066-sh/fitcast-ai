-- =============================================================================
-- FitCast AI 데이터베이스 스키마 v1.0
-- 대상: PostgreSQL 16 이상 (ON DELETE SET NULL (열 목록) 문법에 15 이상 필요)
-- 기준 문서: FitCast AI PRD v1.1 10장 "데이터 모델과 API"
-- 작성: 2026-11-17, 개발 1일차
--
-- 구성
--   0. 공통 함수와 도메인
--   1. 사용자·인증      users, user_consents, auth_sessions, user_preferences
--   2. 옷장             clothing_subcategories, product_candidates, clothing_items
--   3. 대화             chat_sessions, chat_messages
--   4. 코디·착용        outfits, outfit_items, wear_logs, feedbacks, user_memories
--   5. 외부 데이터·운영  weather_cache, llm_usage, push_subscriptions
--   6. 뷰               item_wear_stats
--   7. 시드 데이터      clothing_subcategories (보온 지수 산정표)
--   8. 테이블·열 설명   COMMENT ON
--
-- 규칙
--   - 모든 기본 키는 uuid(gen_random_uuid()). 단, 로그성 테이블 llm_usage는 bigint.
--   - 시각은 timestamptz(UTC 저장), 날짜 경계(오전 4시, Asia/Seoul)는 앱에서 계산한다.
--   - 값 목록은 ENUM 타입 대신 도메인과 CHECK로 둔다. 값 추가·삭제를 ALTER DOMAIN으로 할 수 있다.
--   - 사용자 소유 데이터는 users 삭제 시 함께 삭제된다(ON DELETE CASCADE).
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- 0. 공통 함수와 도메인
-- -----------------------------------------------------------------------------

-- updated_at 열을 행 수정 시각으로 갱신한다.
CREATE FUNCTION set_updated_at() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;
END;
$$;

-- 의류 대분류. 코디 슬롯도 같은 값을 쓴다.
CREATE DOMAIN clothing_category AS text
  CHECK (VALUE IN ('top', 'bottom', 'outer', 'dress', 'shoes', 'accessory'));

-- 16색 팔레트 (PRD 10장 "16색 팔레트"의 구체 값, 1일차 제안)
CREATE DOMAIN palette_color AS text
  CHECK (VALUE IN (
    'black', 'white', 'ivory', 'gray', 'beige', 'brown', 'khaki', 'navy',
    'blue', 'sky_blue', 'green', 'red', 'pink', 'orange', 'yellow', 'purple'));

-- 스타일 목록 (온보딩 선호 스타일, 아이템 스타일 공용)
CREATE DOMAIN style_list AS text[]
  CHECK (VALUE <@ ARRAY['casual', 'minimal', 'street', 'formal', 'sporty', 'classic']::text[]);

-- 계절 목록
CREATE DOMAIN season_list AS text[]
  CHECK (VALUE <@ ARRAY['spring', 'summer', 'fall', 'winter']::text[]);

-- 외부 링크는 http(s)만 허용한다(javascript: 등 스킴 차단).
CREATE DOMAIN web_url AS text
  CHECK (VALUE ~ '^https?://' AND char_length(VALUE) <= 2048);

-- 기상청 단기예보 격자 좌표 (X 1~149, Y 1~253)
CREATE DOMAIN kma_grid_x AS smallint CHECK (VALUE BETWEEN 1 AND 149);
CREATE DOMAIN kma_grid_y AS smallint CHECK (VALUE BETWEEN 1 AND 253);


-- -----------------------------------------------------------------------------
-- 1. 사용자·인증
-- -----------------------------------------------------------------------------

-- 사용자. 카카오·구글 소셜 로그인 사용자와 가입 없는 데모 체험 사용자를 함께 둔다.
-- 데모 사용자는 체험 시작 시 만들고 demo_expires_at 이후 정리 작업이 삭제한다.
CREATE TABLE users (
  id                uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
  auth_provider     text        NOT NULL CHECK (auth_provider IN ('kakao', 'google', 'demo')),
  provider_user_id  text        CHECK (char_length(provider_user_id) BETWEEN 1 AND 128),
  email             text        CHECK (char_length(email) <= 254),
  nickname          text        NOT NULL CHECK (char_length(nickname) BETWEEN 1 AND 20),
  demo_expires_at   timestamptz,
  last_login_at     timestamptz,
  created_at        timestamptz NOT NULL DEFAULT now(),
  updated_at        timestamptz NOT NULL DEFAULT now(),
  deleted_at        timestamptz,  -- 탈퇴 요청 시각. 파기 작업이 7일 이내 행을 삭제한다.
  CONSTRAINT users_provider_id_chk
    CHECK ((auth_provider = 'demo') = (provider_user_id IS NULL)),
  CONSTRAINT users_demo_expiry_chk
    CHECK ((auth_provider = 'demo') = (demo_expires_at IS NOT NULL))
);
-- 같은 소셜 계정은 활성 사용자 1명. 탈퇴 처리 중인 계정이 있어도 재가입할 수 있다.
CREATE UNIQUE INDEX users_provider_uq ON users (auth_provider, provider_user_id)
  WHERE provider_user_id IS NOT NULL AND deleted_at IS NULL;
CREATE INDEX users_deleted_at_idx ON users (deleted_at) WHERE deleted_at IS NOT NULL;
CREATE INDEX users_demo_expires_idx ON users (demo_expires_at) WHERE demo_expires_at IS NOT NULL;
CREATE TRIGGER users_set_updated_at BEFORE UPDATE ON users
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 약관·개인정보 처리방침·위치정보 이용 동의 기록 (SCR-002, NFR-13)
CREATE TABLE user_consents (
  id            uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       uuid        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  consent_type  text        NOT NULL CHECK (consent_type IN ('terms', 'privacy', 'location')),
  version       text        NOT NULL CHECK (char_length(version) BETWEEN 1 AND 20),
  agreed_at     timestamptz NOT NULL DEFAULT now(),
  withdrawn_at  timestamptz,
  CONSTRAINT user_consents_uq UNIQUE (user_id, consent_type, version),
  CONSTRAINT user_consents_withdrawn_chk CHECK (withdrawn_at IS NULL OR withdrawn_at >= agreed_at)
);

-- 로그인 세션. 쿠키에는 임의 토큰을, DB에는 그 SHA-256 해시만 저장한다 (FR-AUTH-02).
CREATE TABLE auth_sessions (
  id            uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       uuid        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  token_hash    bytea       NOT NULL UNIQUE CHECK (octet_length(token_hash) = 32),
  created_at    timestamptz NOT NULL DEFAULT now(),
  last_seen_at  timestamptz NOT NULL DEFAULT now(),
  expires_at    timestamptz NOT NULL,
  revoked_at    timestamptz,
  CONSTRAINT auth_sessions_expiry_chk CHECK (expires_at > created_at)
);
CREATE INDEX auth_sessions_user_idx ON auth_sessions (user_id);
CREATE INDEX auth_sessions_expires_idx ON auth_sessions (expires_at);

-- 추천 설정 (사용자당 1행). 위치는 기상청 격자와 행정동명만 저장한다 (NFR-12).
-- 체감 보정값 = 민감도 기본값(단계 x 1.5) + 피드백 누적값, -4.0~+4.0으로 제한.
--   민감도 -2(추위 많이 탐) -> -3.0, -1 -> -1.5, 0 -> 0, +1 -> +1.5, +2(더위 많이 탐) -> +3.0
--   추천 기준 온도 = 외출 시간대 최저 체감 온도 + temp_offset_c
CREATE TABLE user_preferences (
  user_id            uuid         PRIMARY KEY REFERENCES users (id) ON DELETE CASCADE,
  region_name        text         NOT NULL CHECK (char_length(region_name) BETWEEN 1 AND 60),
  grid_x             kma_grid_x   NOT NULL,
  grid_y             kma_grid_y   NOT NULL,
  sensitivity_level  smallint     NOT NULL DEFAULT 0 CHECK (sensitivity_level BETWEEN -2 AND 2),
  feedback_offset_c  numeric(3,1) NOT NULL DEFAULT 0
                     CHECK (feedback_offset_c BETWEEN -4 AND 4
                            AND feedback_offset_c * 2 = trunc(feedback_offset_c * 2)),
  temp_offset_c      numeric(3,1) GENERATED ALWAYS AS (
                       greatest(-4.0, least(4.0, sensitivity_level * 1.5 + feedback_offset_c))
                     ) STORED,
  preferred_styles   style_list   NOT NULL DEFAULT '{}'
                     CHECK (cardinality(preferred_styles) <= 3),
  outing_start       time         NOT NULL DEFAULT '08:00',
  outing_end         time         NOT NULL DEFAULT '20:00',
  notify_time        time,        -- NULL이면 아침 알림 꺼짐 (v1.1)
  created_at         timestamptz  NOT NULL DEFAULT now(),
  updated_at         timestamptz  NOT NULL DEFAULT now(),
  CONSTRAINT user_preferences_outing_chk CHECK (outing_start < outing_end)
);
CREATE TRIGGER user_preferences_set_updated_at BEFORE UPDATE ON user_preferences
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();


-- -----------------------------------------------------------------------------
-- 2. 옷장
-- -----------------------------------------------------------------------------

-- 세부 종류와 보온 지수 기본값 (PRD 9장 "보온 지수 산정"). 시드 데이터는 7절.
-- 아이템 보온 지수 = clamp(base_warmth + 두께 보정(얇음 -1, 보통 0, 두꺼움 +1), 1, 5)
CREATE TABLE clothing_subcategories (
  code         text              PRIMARY KEY CHECK (code ~ '^[a-z][a-z_]*$'),
  category     clothing_category NOT NULL,
  name_ko      text              NOT NULL UNIQUE,
  base_warmth  smallint          NOT NULL CHECK (base_warmth BETWEEN 1 AND 5),
  sort_order   smallint          NOT NULL DEFAULT 0,
  CONSTRAINT clothing_subcategories_code_category_uq UNIQUE (code, category)
);

-- 쇼핑 추천 후보 상품 (v2, FR-SHP-02). 가상 아이템이 참조하므로 clothing_items보다 먼저 만든다.
CREATE TABLE product_candidates (
  id                   uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id              uuid        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  gap_type             text        NOT NULL CHECK (char_length(gap_type) BETWEEN 1 AND 40),
  search_query         text        NOT NULL CHECK (char_length(search_query) BETWEEN 1 AND 100),
  external_product_id  text        NOT NULL CHECK (char_length(external_product_id) BETWEEN 1 AND 64),
  title                text        NOT NULL CHECK (char_length(title) BETWEEN 1 AND 200),
  price                integer     NOT NULL CHECK (price >= 0),
  mall_name            text        CHECK (char_length(mall_name) <= 100),
  link                 web_url     NOT NULL,
  image_url            web_url,
  fetched_at           timestamptz NOT NULL DEFAULT now(),  -- 24시간 지나면 가격 재조회
  created_at           timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT product_candidates_uq UNIQUE (user_id, external_product_id)
);

-- 의류 아이템. 실제 보유 아이템과 구매 전 가상 아이템(v2)을 함께 둔다.
-- 이미지는 URL이 아니라 스토리지 객체 키를 저장하고, 응답 시 만료 시간이 있는 서명 URL로 바꾼다 (NFR-10).
CREATE TABLE clothing_items (
  id                    uuid              PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id               uuid              NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  name                  text              NOT NULL CHECK (char_length(name) BETWEEN 1 AND 30),
  category              clothing_category NOT NULL,
  subcategory           text              NOT NULL,
  color_primary         palette_color     NOT NULL,
  color_secondary       palette_color,
  thickness             text              NOT NULL CHECK (thickness IN ('thin', 'medium', 'thick')),
  warmth                smallint          NOT NULL CHECK (warmth BETWEEN 1 AND 5),
  warmth_is_manual      boolean           NOT NULL DEFAULT false,  -- 사용자가 직접 고친 값이면 재계산하지 않는다
  seasons               season_list       NOT NULL CHECK (cardinality(seasons) >= 1),
  styles                style_list        NOT NULL DEFAULT '{}',
  material              text              CHECK (char_length(material) <= 30),
  waterproof            boolean           NOT NULL DEFAULT false,
  windproof             boolean           NOT NULL DEFAULT false,
  -- 이미지 (보유 아이템): 원본, 화면용 960px WebP, 썸네일 320px WebP
  original_key          text              CHECK (char_length(original_key) <= 512),
  display_key           text              CHECK (char_length(display_key) <= 512),
  thumb_key             text              CHECK (char_length(thumb_key) <= 512),
  bg_removed            boolean           NOT NULL DEFAULT false,  -- v1.1 배경 제거 적용 여부
  external_image_url    web_url,                                   -- 가상 아이템의 상품 이미지
  image_hash            bigint,                                    -- 중복 등록 의심 탐지용 지각 해시
  ai_confidence         jsonb             CHECK (jsonb_typeof(ai_confidence) = 'object'),
  -- 상태: active(사용 중), laundry(세탁 중, 추천 제외), deleted(삭제됨, 30일간 복구 가능)
  status                text              NOT NULL DEFAULT 'active'
                        CHECK (status IN ('active', 'laundry', 'deleted')),
  deleted_at            timestamptz,
  -- 가상 아이템 (v2)
  is_virtual            boolean           NOT NULL DEFAULT false,
  virtual_expires_at    timestamptz,
  product_candidate_id  uuid              REFERENCES product_candidates (id) ON DELETE SET NULL,
  product_url           web_url,
  product_price         integer           CHECK (product_price >= 0),
  created_at            timestamptz       NOT NULL DEFAULT now(),
  updated_at            timestamptz       NOT NULL DEFAULT now(),
  -- outfit_items가 (아이템, 슬롯) 쌍으로 참조하기 위한 키
  CONSTRAINT clothing_items_id_category_uq UNIQUE (id, category),
  -- 세부 종류는 대분류와 맞아야 한다 (예: '니트'는 top만)
  CONSTRAINT clothing_items_subcategory_fk FOREIGN KEY (subcategory, category)
    REFERENCES clothing_subcategories (code, category) ON UPDATE CASCADE,
  CONSTRAINT clothing_items_deleted_chk
    CHECK ((status = 'deleted') = (deleted_at IS NOT NULL)),
  CONSTRAINT clothing_items_colors_chk
    CHECK (color_secondary IS NULL OR color_secondary <> color_primary),
  CONSTRAINT clothing_items_keys_chk
    CHECK ((original_key IS NULL) = (display_key IS NULL)
           AND (display_key IS NULL) = (thumb_key IS NULL)),
  CONSTRAINT clothing_items_image_chk
    CHECK (original_key IS NOT NULL OR external_image_url IS NOT NULL),
  CONSTRAINT clothing_items_bg_chk
    CHECK (NOT bg_removed OR original_key IS NOT NULL),
  CONSTRAINT clothing_items_virtual_chk
    CHECK (is_virtual = (virtual_expires_at IS NOT NULL)),
  CONSTRAINT clothing_items_virtual_product_chk
    CHECK (NOT is_virtual OR product_url IS NOT NULL)
);
CREATE INDEX clothing_items_user_created_idx ON clothing_items (user_id, created_at DESC);
CREATE INDEX clothing_items_user_category_idx ON clothing_items (user_id, category)
  WHERE status = 'active' AND NOT is_virtual;           -- 에이전트 옷장 검색
CREATE INDEX clothing_items_deleted_idx ON clothing_items (deleted_at)
  WHERE deleted_at IS NOT NULL;                         -- 30일 지난 삭제 아이템 파기 작업
CREATE INDEX clothing_items_virtual_expires_idx ON clothing_items (virtual_expires_at)
  WHERE is_virtual;                                     -- 가상 아이템 만료 작업
CREATE INDEX clothing_items_product_idx ON clothing_items (product_candidate_id)
  WHERE product_candidate_id IS NOT NULL;
CREATE TRIGGER clothing_items_set_updated_at BEFORE UPDATE ON clothing_items
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();


-- -----------------------------------------------------------------------------
-- 3. 대화
-- -----------------------------------------------------------------------------

CREATE TABLE chat_sessions (
  id          uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     uuid        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  title       text        CHECK (char_length(title) <= 50),
  created_at  timestamptz NOT NULL DEFAULT now(),
  updated_at  timestamptz NOT NULL DEFAULT now()  -- 마지막 메시지 시각. 대화 목록 정렬에 쓴다.
);
CREATE INDEX chat_sessions_user_idx ON chat_sessions (user_id, updated_at DESC);
CREATE TRIGGER chat_sessions_set_updated_at BEFORE UPDATE ON chat_sessions
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 채팅 메시지. 화면 재현과 에이전트 대화 맥락 복원의 기준 데이터다.
-- 에이전트는 매 요청마다 최근 20턴을 이 테이블에서 읽어 그래프 상태를 만든다(LangGraph 체크포인트 미사용).
CREATE TABLE chat_messages (
  id            uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id    uuid        NOT NULL REFERENCES chat_sessions (id) ON DELETE CASCADE,
  role          text        NOT NULL CHECK (role IN ('user', 'assistant')),
  content       text        NOT NULL DEFAULT '' CHECK (char_length(content) <= 10000),
  client_id     uuid,       -- 사용자 메시지의 클라이언트 생성 ID. 재전송 중복을 막는다.
  tool_calls    jsonb       NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(tool_calls) = 'array'),
  cards         jsonb       NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(cards) = 'array'),
  status        text        NOT NULL DEFAULT 'complete'
                CHECK (status IN ('streaming', 'complete', 'error', 'cancelled')),
  error_code    text        CHECK (char_length(error_code) <= 50),
  created_at    timestamptz NOT NULL DEFAULT now(),
  completed_at  timestamptz,
  CONSTRAINT chat_messages_client_uq UNIQUE (session_id, client_id),
  CONSTRAINT chat_messages_user_chk
    CHECK (role <> 'user' OR (char_length(content) BETWEEN 1 AND 500 AND status = 'complete')),
  CONSTRAINT chat_messages_error_chk
    CHECK ((status = 'error') = (error_code IS NOT NULL))
);
CREATE INDEX chat_messages_session_idx ON chat_messages (session_id, created_at);


-- -----------------------------------------------------------------------------
-- 4. 코디·착용
-- -----------------------------------------------------------------------------

-- 코디. 홈의 오늘의 코디(today), 채팅 추천(chat), 가상 아이템 시뮬레이션(simulation).
-- 확정 여부는 wear_logs에 행이 있는지로 판단한다(상태를 한 곳에만 둔다).
CREATE TABLE outfits (
  id               uuid         PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          uuid         NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  source           text         NOT NULL CHECK (source IN ('today', 'chat', 'simulation')),
  for_date         date,        -- 오늘의 코디가 대상으로 하는 날짜 (캐시 조회용)
  chat_message_id  uuid         REFERENCES chat_messages (id) ON DELETE SET NULL,
  title            text         NOT NULL CHECK (char_length(title) BETWEEN 1 AND 15),
  occasion         text         CHECK (char_length(occasion) <= 30),
  target_temp_c    numeric(4,1) NOT NULL CHECK (target_temp_c BETWEEN -40 AND 50),
  badges           text[]       NOT NULL DEFAULT '{}' CHECK (cardinality(badges) <= 2),
  reason_weather   text         NOT NULL CHECK (char_length(reason_weather) BETWEEN 1 AND 200),
  reason_tpo       text         CHECK (char_length(reason_tpo) <= 200),
  is_saved         boolean      NOT NULL DEFAULT false,
  created_at       timestamptz  NOT NULL DEFAULT now(),
  updated_at       timestamptz  NOT NULL DEFAULT now(),
  CONSTRAINT outfits_today_date_chk CHECK ((source = 'today') = (for_date IS NOT NULL))
);
CREATE INDEX outfits_user_created_idx ON outfits (user_id, created_at DESC);
CREATE INDEX outfits_today_idx ON outfits (user_id, for_date DESC) WHERE source = 'today';
CREATE INDEX outfits_saved_idx ON outfits (user_id, created_at DESC) WHERE is_saved;
CREATE INDEX outfits_message_idx ON outfits (chat_message_id) WHERE chat_message_id IS NOT NULL;
CREATE TRIGGER outfits_set_updated_at BEFORE UPDATE ON outfits
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 코디 구성 아이템. 슬롯은 아이템의 대분류와 같아야 한다(복합 외래 키로 보장).
-- 아이템이 영구 삭제되면 item_id만 NULL이 되고 슬롯은 남아 기록에 "삭제된 아이템"으로 보인다.
CREATE TABLE outfit_items (
  id         uuid              PRIMARY KEY DEFAULT gen_random_uuid(),
  outfit_id  uuid              NOT NULL REFERENCES outfits (id) ON DELETE CASCADE,
  slot       clothing_category NOT NULL,
  item_id    uuid,
  CONSTRAINT outfit_items_item_fk FOREIGN KEY (item_id, slot)
    REFERENCES clothing_items (id, category)
    ON UPDATE CASCADE
    ON DELETE SET NULL (item_id)
);
CREATE INDEX outfit_items_outfit_idx ON outfit_items (outfit_id);
-- 액세서리를 뺀 슬롯은 코디당 하나
CREATE UNIQUE INDEX outfit_items_slot_uq ON outfit_items (outfit_id, slot) WHERE slot <> 'accessory';
-- 같은 아이템을 한 코디에 두 번 넣지 않는다
CREATE UNIQUE INDEX outfit_items_item_uq ON outfit_items (outfit_id, item_id) WHERE item_id IS NOT NULL;
CREATE INDEX outfit_items_item_idx ON outfit_items (item_id) WHERE item_id IS NOT NULL;

-- 착용 기록. 코디 확정 시 1행. 사용자당 하루 하나 (FR-AGT-06).
CREATE TABLE wear_logs (
  id                uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id           uuid        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  outfit_id         uuid        NOT NULL UNIQUE REFERENCES outfits (id) ON DELETE CASCADE,
  worn_date         date        NOT NULL,  -- 오전 4시 기준 날짜 (Asia/Seoul)
  weather_snapshot  jsonb       NOT NULL CHECK (jsonb_typeof(weather_snapshot) = 'object'),
  created_at        timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT wear_logs_user_date_uq UNIQUE (user_id, worn_date)
);

-- 착용 피드백 (v1.1, FR-FBK-01). 바텀시트와 채팅 발화를 같은 행으로 기록한다. 사용자당 하루 하나.
-- offset_delta는 실제로 적용된 보정값 변화량이다(상한·하한에 걸리면 0).
CREATE TABLE feedbacks (
  id             uuid         PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id        uuid         NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  feedback_date  date         NOT NULL,
  wear_log_id    uuid         UNIQUE REFERENCES wear_logs (id) ON DELETE SET NULL,
  feeling        text         NOT NULL CHECK (feeling IN ('cold', 'ok', 'hot')),
  reasons        text[]       NOT NULL DEFAULT '{}'
                 CHECK (reasons <@ ARRAY['wind', 'indoor_heating', 'precipitation', 'activity']::text[]),
  note           text         CHECK (char_length(note) <= 100),
  offset_delta   numeric(2,1) NOT NULL DEFAULT 0 CHECK (offset_delta IN (-0.5, 0, 0.5)),
  source         text         NOT NULL CHECK (source IN ('sheet', 'chat')),
  created_at     timestamptz  NOT NULL DEFAULT now(),
  updated_at     timestamptz  NOT NULL DEFAULT now(),
  CONSTRAINT feedbacks_user_date_uq UNIQUE (user_id, feedback_date)
);
CREATE TRIGGER feedbacks_set_updated_at BEFORE UPDATE ON feedbacks
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 조건부 메모리 (v1.1, FR-FBK-03). 조건과 효과 쌍은 사용자당 하나이며,
-- 같은 피드백이 반복되면 evidence_count를 늘린다. 조건 4종 x 효과 5종이라 최대 20개다.
CREATE TABLE user_memories (
  id                  uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id             uuid        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  condition           text        NOT NULL
                      CHECK (condition IN ('wind', 'indoor_heating', 'precipitation', 'activity')),
  effect              text        NOT NULL
                      CHECK (effect IN ('warmer', 'cooler', 'prefer_windproof', 'prefer_waterproof', 'prefer_layers')),
  description         text        NOT NULL CHECK (char_length(description) BETWEEN 1 AND 100),
  evidence_count      smallint    NOT NULL DEFAULT 1 CHECK (evidence_count >= 1),
  source_feedback_id  uuid        REFERENCES feedbacks (id) ON DELETE SET NULL,
  created_at          timestamptz NOT NULL DEFAULT now(),
  updated_at          timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT user_memories_uq UNIQUE (user_id, condition, effect)
);
CREATE INDEX user_memories_feedback_idx ON user_memories (source_feedback_id)
  WHERE source_feedback_id IS NOT NULL;
CREATE TRIGGER user_memories_set_updated_at BEFORE UPDATE ON user_memories
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();


-- -----------------------------------------------------------------------------
-- 5. 외부 데이터·운영
-- -----------------------------------------------------------------------------

-- 날씨 캐시. 격자·공급원별 최신 응답 1행. expires_at이 지나도 행을 남겨
-- 외부 API 장애 때 "마지막 성공 데이터"로 쓴다 (12장).
CREATE TABLE weather_cache (
  source      text        NOT NULL CHECK (source IN ('kma', 'owm')),
  grid_x      kma_grid_x  NOT NULL,
  grid_y      kma_grid_y  NOT NULL,
  base_time   timestamptz NOT NULL,  -- 예보 발표 시각
  fetched_at  timestamptz NOT NULL DEFAULT now(),
  expires_at  timestamptz NOT NULL,  -- 조회 후 10분
  payload     jsonb       NOT NULL CHECK (jsonb_typeof(payload) = 'object'),  -- 내부 날씨 스키마로 변환한 값
  PRIMARY KEY (source, grid_x, grid_y),
  CONSTRAINT weather_cache_expiry_chk CHECK (expires_at > fetched_at)
);

-- AI 호출 사용량 (NFR-18). 월 예산 상한 확인, 데모 세션 추천 횟수 제한, 응답 시간 측정에 쓴다.
-- 대화 내용은 저장하지 않으며, 사용자가 탈퇴해도 비용 집계를 위해 user_id만 비운다.
-- chat_message_id는 외래 키 없이 참고용으로만 둔다. 탈퇴 시 users와 chat_messages 두 경로에서
-- 같은 행을 동시에 SET NULL 하면 외래 키 검사가 실패하는 문제가 있어서다(1일차 테스트에서 확인).
CREATE TABLE llm_usage (
  id                  bigint        GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id             uuid          REFERENCES users (id) ON DELETE SET NULL,
  purpose             text          NOT NULL
                      CHECK (purpose IN ('chat', 'today_outfit', 'tagging', 'gap_analysis')),
  model               text          NOT NULL CHECK (char_length(model) BETWEEN 1 AND 100),
  chat_message_id     uuid,         -- 참고용 (외래 키 없음)
  input_tokens        integer       NOT NULL DEFAULT 0 CHECK (input_tokens >= 0),
  output_tokens       integer       NOT NULL DEFAULT 0 CHECK (output_tokens >= 0),
  cache_read_tokens   integer       NOT NULL DEFAULT 0 CHECK (cache_read_tokens >= 0),
  cache_write_tokens  integer       NOT NULL DEFAULT 0 CHECK (cache_write_tokens >= 0),
  cost_usd            numeric(10,6) NOT NULL DEFAULT 0 CHECK (cost_usd >= 0),
  tool_call_count     smallint      NOT NULL DEFAULT 0 CHECK (tool_call_count BETWEEN 0 AND 6),
  first_token_ms      integer       CHECK (first_token_ms >= 0),
  total_ms            integer       CHECK (total_ms >= 0),
  error_code          text          CHECK (char_length(error_code) <= 50),
  created_at          timestamptz   NOT NULL DEFAULT now()
);
CREATE INDEX llm_usage_created_idx ON llm_usage (created_at);
CREATE INDEX llm_usage_user_idx ON llm_usage (user_id, purpose, created_at);
CREATE INDEX llm_usage_message_idx ON llm_usage (chat_message_id) WHERE chat_message_id IS NOT NULL;

-- 웹 푸시 구독 (v1.1, FR-NTF-01)
CREATE TABLE push_subscriptions (
  id               uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          uuid        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  endpoint         text        NOT NULL UNIQUE CHECK (endpoint ~ '^https://' AND char_length(endpoint) <= 2048),
  p256dh           text        NOT NULL CHECK (char_length(p256dh) <= 200),
  auth_secret      text        NOT NULL CHECK (char_length(auth_secret) <= 100),
  created_at       timestamptz NOT NULL DEFAULT now(),
  last_success_at  timestamptz,
  failure_count    smallint    NOT NULL DEFAULT 0 CHECK (failure_count >= 0)
);
CREATE INDEX push_subscriptions_user_idx ON push_subscriptions (user_id);


-- -----------------------------------------------------------------------------
-- 6. 뷰
-- -----------------------------------------------------------------------------

-- 아이템별 착용 횟수와 마지막 착용일 (FR-WRD-06).
-- 확정·확정 취소가 wear_logs 행의 추가·삭제이므로 따로 카운터를 두지 않고 매번 계산한다.
CREATE VIEW item_wear_stats AS
SELECT oi.item_id,
       count(*)::integer AS wear_count,
       max(w.worn_date)  AS last_worn_date
FROM wear_logs w
JOIN outfit_items oi ON oi.outfit_id = w.outfit_id
WHERE oi.item_id IS NOT NULL
GROUP BY oi.item_id;


-- -----------------------------------------------------------------------------
-- 7. 시드 데이터: 세부 종류와 보온 지수 기본값
--    아우터·상의·하의는 PRD 9장 표 그대로. 원피스·신발·액세서리는 1일차 제안값.
-- -----------------------------------------------------------------------------

INSERT INTO clothing_subcategories (code, category, name_ko, base_warmth, sort_order) VALUES
  -- 아우터
  ('padding',            'outer',     '패딩',               5, 10),
  ('wool_coat',          'outer',     '울 코트',            4, 20),
  ('mustang',            'outer',     '무스탕',             4, 30),
  ('trench_coat',        'outer',     '트렌치코트',         3, 40),
  ('jacket',             'outer',     '자켓',               3, 50),
  ('jumper',             'outer',     '점퍼',               3, 60),
  ('windbreaker',        'outer',     '바람막이',           2, 70),
  ('cardigan',           'outer',     '가디건',             2, 80),
  -- 상의
  ('knit',               'top',       '니트',               3, 10),
  ('sweatshirt',         'top',       '맨투맨',             3, 20),
  ('hoodie',             'top',       '후드',               3, 30),
  ('long_sleeve_tee',    'top',       '긴팔 티',            2, 40),
  ('shirt',              'top',       '셔츠',               2, 50),
  ('short_sleeve_tee',   'top',       '반팔',               1, 60),
  ('sleeveless',         'top',       '민소매',             1, 70),
  -- 하의
  ('jeans',              'bottom',    '청바지',             3, 10),
  ('slacks',             'bottom',    '슬랙스',             2, 20),
  ('cotton_pants',       'bottom',    '면바지',             2, 30),
  ('shorts',             'bottom',    '반바지',             1, 40),
  ('skirt',              'bottom',    '스커트',             1, 50),
  -- 원피스 (상의 기준)
  ('long_sleeve_dress',  'dress',     '긴팔 원피스',        2, 10),
  ('short_sleeve_dress', 'dress',     '반팔·민소매 원피스', 1, 20),
  -- 신발
  ('boots',              'shoes',     '부츠',               4, 10),
  ('sneakers',           'shoes',     '운동화',             2, 20),
  ('dress_shoes',        'shoes',     '구두·로퍼',          2, 30),
  ('sandals',            'shoes',     '샌들·슬리퍼',        1, 40),
  -- 액세서리
  ('muffler',            'accessory', '목도리·머플러',      4, 10),
  ('gloves',             'accessory', '장갑',               4, 20),
  ('hat',                'accessory', '모자',               2, 30),
  ('bag',                'accessory', '가방',               1, 40),
  ('accessory_etc',      'accessory', '기타 액세서리',      1, 50);

-- -----------------------------------------------------------------------------
-- 8. 테이블·열 설명 (DB 카탈로그에 저장되어 설계서와 관리 도구에서 보인다)
-- -----------------------------------------------------------------------------

COMMENT ON TABLE users IS '사용자. 카카오·구글 로그인 사용자와 가입 없는 데모 사용자';
COMMENT ON COLUMN users.id IS '사용자 ID';
COMMENT ON COLUMN users.auth_provider IS '로그인 제공자: kakao, google, demo';
COMMENT ON COLUMN users.provider_user_id IS '제공자 회원 번호. 데모 사용자는 NULL';
COMMENT ON COLUMN users.email IS '제공자가 준 이메일 (선택 항목)';
COMMENT ON COLUMN users.nickname IS '표시 이름 (20자 이내)';
COMMENT ON COLUMN users.demo_expires_at IS '데모 사용자 만료 시각 (체험 시작 후 24시간)';
COMMENT ON COLUMN users.last_login_at IS '마지막 로그인 시각';
COMMENT ON COLUMN users.created_at IS '생성 시각';
COMMENT ON COLUMN users.updated_at IS '수정 시각 (트리거가 갱신)';
COMMENT ON COLUMN users.deleted_at IS '탈퇴 요청 시각. 파기 작업이 7일 이내 행을 삭제';

COMMENT ON TABLE user_consents IS '약관·개인정보 처리방침·위치정보 이용 동의 기록';
COMMENT ON COLUMN user_consents.id IS '동의 기록 ID';
COMMENT ON COLUMN user_consents.user_id IS '사용자';
COMMENT ON COLUMN user_consents.consent_type IS 'terms 이용약관, privacy 개인정보 처리방침, location 위치정보 이용';
COMMENT ON COLUMN user_consents.version IS '동의한 문서 버전 (예: 2026-11)';
COMMENT ON COLUMN user_consents.agreed_at IS '동의 시각';
COMMENT ON COLUMN user_consents.withdrawn_at IS '철회 시각';

COMMENT ON TABLE auth_sessions IS '로그인 세션. 쿠키의 토큰 원문 대신 해시만 저장';
COMMENT ON COLUMN auth_sessions.id IS '세션 ID';
COMMENT ON COLUMN auth_sessions.user_id IS '사용자';
COMMENT ON COLUMN auth_sessions.token_hash IS '세션 토큰의 SHA-256 해시 (32바이트)';
COMMENT ON COLUMN auth_sessions.created_at IS '발급 시각';
COMMENT ON COLUMN auth_sessions.last_seen_at IS '마지막 요청 시각';
COMMENT ON COLUMN auth_sessions.expires_at IS '만료 시각 (발급 후 30일)';
COMMENT ON COLUMN auth_sessions.revoked_at IS '로그아웃 등으로 무효화한 시각';

COMMENT ON TABLE user_preferences IS '추천 설정 (사용자당 1행)';
COMMENT ON COLUMN user_preferences.user_id IS '사용자';
COMMENT ON COLUMN user_preferences.region_name IS '기본 지역 행정동명';
COMMENT ON COLUMN user_preferences.grid_x IS '기상청 격자 X (1~149)';
COMMENT ON COLUMN user_preferences.grid_y IS '기상청 격자 Y (1~253)';
COMMENT ON COLUMN user_preferences.sensitivity_level IS '체감 민감도: -2 추위 많이 탐 ~ +2 더위 많이 탐';
COMMENT ON COLUMN user_preferences.feedback_offset_c IS '착용 피드백으로 누적된 보정값 (0.5°C 단위, -4~+4)';
COMMENT ON COLUMN user_preferences.temp_offset_c IS '체감 보정값 = 민감도 x 1.5 + 피드백 누적값, -4~+4 (계산 열)';
COMMENT ON COLUMN user_preferences.preferred_styles IS '선호 스타일 (최대 3개)';
COMMENT ON COLUMN user_preferences.outing_start IS '기본 외출 시작 시각';
COMMENT ON COLUMN user_preferences.outing_end IS '기본 외출 종료 시각';
COMMENT ON COLUMN user_preferences.notify_time IS '아침 알림 시각. NULL이면 알림 꺼짐 (v1.1)';
COMMENT ON COLUMN user_preferences.created_at IS '생성 시각';
COMMENT ON COLUMN user_preferences.updated_at IS '수정 시각 (트리거가 갱신)';

COMMENT ON TABLE clothing_subcategories IS '세부 종류와 보온 지수 기본값 (참조 데이터)';
COMMENT ON COLUMN clothing_subcategories.code IS '세부 종류 코드';
COMMENT ON COLUMN clothing_subcategories.category IS '대분류';
COMMENT ON COLUMN clothing_subcategories.name_ko IS '화면 표시 이름';
COMMENT ON COLUMN clothing_subcategories.base_warmth IS '보온 지수 기본값 (1~5)';
COMMENT ON COLUMN clothing_subcategories.sort_order IS '선택 목록 표시 순서';

COMMENT ON TABLE product_candidates IS '쇼핑 추천 후보 상품 (v2)';
COMMENT ON COLUMN product_candidates.id IS '후보 상품 ID';
COMMENT ON COLUMN product_candidates.user_id IS '사용자';
COMMENT ON COLUMN product_candidates.gap_type IS '부족 유형 코드 (예: windproof_outer)';
COMMENT ON COLUMN product_candidates.search_query IS '쇼핑 검색어';
COMMENT ON COLUMN product_candidates.external_product_id IS '쇼핑 검색 API의 상품 ID';
COMMENT ON COLUMN product_candidates.title IS '상품명 (HTML 태그 제거 후)';
COMMENT ON COLUMN product_candidates.price IS '최저가 (원)';
COMMENT ON COLUMN product_candidates.mall_name IS '쇼핑몰 이름';
COMMENT ON COLUMN product_candidates.link IS '구매 링크';
COMMENT ON COLUMN product_candidates.image_url IS '상품 이미지 URL';
COMMENT ON COLUMN product_candidates.fetched_at IS '가격 조회 시각. 24시간 지나면 재조회';
COMMENT ON COLUMN product_candidates.created_at IS '생성 시각';

COMMENT ON TABLE clothing_items IS '의류 아이템. 보유 아이템과 구매 전 가상 아이템';
COMMENT ON COLUMN clothing_items.id IS '아이템 ID';
COMMENT ON COLUMN clothing_items.user_id IS '소유 사용자';
COMMENT ON COLUMN clothing_items.name IS '아이템 이름 (30자 이내)';
COMMENT ON COLUMN clothing_items.category IS '대분류: top, bottom, outer, dress, shoes, accessory';
COMMENT ON COLUMN clothing_items.subcategory IS '세부 종류 코드 (대분류와 맞아야 함)';
COMMENT ON COLUMN clothing_items.color_primary IS '주 색상 (16색 팔레트)';
COMMENT ON COLUMN clothing_items.color_secondary IS '보조 색상 (선택)';
COMMENT ON COLUMN clothing_items.thickness IS '두께: thin, medium, thick';
COMMENT ON COLUMN clothing_items.warmth IS '보온 지수 1~5';
COMMENT ON COLUMN clothing_items.warmth_is_manual IS '사용자가 보온 지수를 직접 고쳤는지. true면 재계산하지 않음';
COMMENT ON COLUMN clothing_items.seasons IS '계절 (1개 이상)';
COMMENT ON COLUMN clothing_items.styles IS '스타일';
COMMENT ON COLUMN clothing_items.material IS '소재 (선택)';
COMMENT ON COLUMN clothing_items.waterproof IS '방수 여부';
COMMENT ON COLUMN clothing_items.windproof IS '방풍 여부';
COMMENT ON COLUMN clothing_items.original_key IS '원본 이미지 스토리지 키';
COMMENT ON COLUMN clothing_items.display_key IS '화면용 이미지 키 (긴 변 960px WebP)';
COMMENT ON COLUMN clothing_items.thumb_key IS '썸네일 키 (긴 변 320px WebP)';
COMMENT ON COLUMN clothing_items.bg_removed IS '배경 제거본을 쓰는지 (v1.1)';
COMMENT ON COLUMN clothing_items.external_image_url IS '가상 아이템의 상품 이미지 URL';
COMMENT ON COLUMN clothing_items.image_hash IS '중복 등록 의심 탐지용 지각 해시 (64비트)';
COMMENT ON COLUMN clothing_items.ai_confidence IS '자동 태깅 속성별 신뢰도 0~1. 0.7 미만은 확인 필요 표시';
COMMENT ON COLUMN clothing_items.status IS 'active 사용 중, laundry 세탁 중(추천 제외), deleted 삭제됨(30일간 복구 가능)';
COMMENT ON COLUMN clothing_items.deleted_at IS '삭제 시각';
COMMENT ON COLUMN clothing_items.is_virtual IS '가상 아이템 여부 (v2)';
COMMENT ON COLUMN clothing_items.virtual_expires_at IS '가상 아이템 만료 시각 (담은 뒤 30일)';
COMMENT ON COLUMN clothing_items.product_candidate_id IS '가상 아이템의 출처 후보 상품';
COMMENT ON COLUMN clothing_items.product_url IS '상품 링크';
COMMENT ON COLUMN clothing_items.product_price IS '담을 때의 가격 (원)';
COMMENT ON COLUMN clothing_items.created_at IS '등록 시각';
COMMENT ON COLUMN clothing_items.updated_at IS '수정 시각 (트리거가 갱신)';

COMMENT ON TABLE chat_sessions IS '스타일리스트 대화';
COMMENT ON COLUMN chat_sessions.id IS '대화 ID';
COMMENT ON COLUMN chat_sessions.user_id IS '사용자';
COMMENT ON COLUMN chat_sessions.title IS '대화 제목 (첫 메시지로 생성)';
COMMENT ON COLUMN chat_sessions.created_at IS '생성 시각';
COMMENT ON COLUMN chat_sessions.updated_at IS '마지막 메시지 시각. 대화 목록 정렬 기준';

COMMENT ON TABLE chat_messages IS '채팅 메시지. 화면 재현과 에이전트 대화 맥락 복원의 기준 데이터';
COMMENT ON COLUMN chat_messages.id IS '메시지 ID';
COMMENT ON COLUMN chat_messages.session_id IS '대화';
COMMENT ON COLUMN chat_messages.role IS 'user 또는 assistant';
COMMENT ON COLUMN chat_messages.content IS '표시 텍스트. 사용자 메시지는 1~500자';
COMMENT ON COLUMN chat_messages.client_id IS '클라이언트가 만든 메시지 ID. 재전송 중복 방지';
COMMENT ON COLUMN chat_messages.tool_calls IS '도구 호출 기록: 이름, 입력 요약, 성공 여부, 소요 시간';
COMMENT ON COLUMN chat_messages.cards IS '코디 카드, 상품 카드, 되묻기 선택지 데이터. 다시 열 때 그대로 렌더링';
COMMENT ON COLUMN chat_messages.status IS 'streaming, complete, error, cancelled';
COMMENT ON COLUMN chat_messages.error_code IS '오류 코드 (status가 error일 때)';
COMMENT ON COLUMN chat_messages.created_at IS '생성 시각';
COMMENT ON COLUMN chat_messages.completed_at IS '응답 완료 시각';

COMMENT ON TABLE outfits IS '코디. 확정 여부는 wear_logs 행으로 판단';
COMMENT ON COLUMN outfits.id IS '코디 ID';
COMMENT ON COLUMN outfits.user_id IS '사용자';
COMMENT ON COLUMN outfits.source IS 'today 홈의 오늘의 코디, chat 채팅 추천, simulation 가상 아이템 시뮬레이션';
COMMENT ON COLUMN outfits.for_date IS '오늘의 코디 대상 날짜 (캐시 조회용)';
COMMENT ON COLUMN outfits.chat_message_id IS '코디를 제안한 채팅 메시지';
COMMENT ON COLUMN outfits.title IS '코디 이름 (15자 이내)';
COMMENT ON COLUMN outfits.occasion IS 'TPO (예: 소개팅, 출근)';
COMMENT ON COLUMN outfits.target_temp_c IS '추천 기준 온도 = 최저 체감 온도 + 체감 보정값';
COMMENT ON COLUMN outfits.badges IS '날씨 배지 (최대 2개)';
COMMENT ON COLUMN outfits.reason_weather IS '날씨 근거 한 문장';
COMMENT ON COLUMN outfits.reason_tpo IS 'TPO 근거 한 문장';
COMMENT ON COLUMN outfits.is_saved IS '사용자가 저장했는지';
COMMENT ON COLUMN outfits.created_at IS '생성 시각';
COMMENT ON COLUMN outfits.updated_at IS '수정 시각 (트리거가 갱신)';

COMMENT ON TABLE outfit_items IS '코디 구성 아이템';
COMMENT ON COLUMN outfit_items.id IS '구성 행 ID';
COMMENT ON COLUMN outfit_items.outfit_id IS '코디';
COMMENT ON COLUMN outfit_items.slot IS '슬롯. 아이템 대분류와 같아야 함 (복합 외래 키)';
COMMENT ON COLUMN outfit_items.item_id IS '아이템. 영구 삭제되면 NULL ("삭제된 아이템"으로 표시)';

COMMENT ON TABLE wear_logs IS '착용 기록. 코디 확정 시 1행, 사용자당 하루 하나';
COMMENT ON COLUMN wear_logs.id IS '착용 기록 ID';
COMMENT ON COLUMN wear_logs.user_id IS '사용자';
COMMENT ON COLUMN wear_logs.outfit_id IS '확정한 코디';
COMMENT ON COLUMN wear_logs.worn_date IS '착용일 (오전 4시 기준, Asia/Seoul)';
COMMENT ON COLUMN wear_logs.weather_snapshot IS '확정 시점의 날씨 요약';
COMMENT ON COLUMN wear_logs.created_at IS '확정 시각';

COMMENT ON TABLE feedbacks IS '착용 피드백 (v1.1). 사용자당 하루 하나, 다시 남기면 갱신';
COMMENT ON COLUMN feedbacks.id IS '피드백 ID';
COMMENT ON COLUMN feedbacks.user_id IS '사용자';
COMMENT ON COLUMN feedbacks.feedback_date IS '피드백 대상 날짜';
COMMENT ON COLUMN feedbacks.wear_log_id IS '착용 기록. 확정 없이 채팅으로 남기면 NULL';
COMMENT ON COLUMN feedbacks.feeling IS 'cold 추웠어요, ok 적당했어요, hot 더웠어요';
COMMENT ON COLUMN feedbacks.reasons IS '이유: wind 바람, indoor_heating 실내 난방, precipitation 비·눈, activity 활동량';
COMMENT ON COLUMN feedbacks.note IS '한 줄 메모 (100자 이내)';
COMMENT ON COLUMN feedbacks.offset_delta IS '실제로 적용된 보정값 변화 (-0.5, 0, +0.5)';
COMMENT ON COLUMN feedbacks.source IS 'sheet 바텀시트, chat 채팅 발화';
COMMENT ON COLUMN feedbacks.created_at IS '생성 시각';
COMMENT ON COLUMN feedbacks.updated_at IS '수정 시각 (트리거가 갱신)';

COMMENT ON TABLE user_memories IS '조건부 메모리 (v1.1). 조건 4종 x 효과 5종, 사용자당 최대 20개';
COMMENT ON COLUMN user_memories.id IS '메모리 ID';
COMMENT ON COLUMN user_memories.user_id IS '사용자';
COMMENT ON COLUMN user_memories.condition IS '조건: wind, indoor_heating, precipitation, activity';
COMMENT ON COLUMN user_memories.effect IS '효과: warmer, cooler, prefer_windproof, prefer_waterproof, prefer_layers';
COMMENT ON COLUMN user_memories.description IS '마이 화면에 보이는 문장 (예: 바람 부는 날 추위를 더 탐)';
COMMENT ON COLUMN user_memories.evidence_count IS '근거가 된 피드백 수';
COMMENT ON COLUMN user_memories.source_feedback_id IS '메모리를 처음 만든 피드백';
COMMENT ON COLUMN user_memories.created_at IS '생성 시각';
COMMENT ON COLUMN user_memories.updated_at IS '수정 시각 (트리거가 갱신)';

COMMENT ON TABLE weather_cache IS '날씨 캐시. 격자·공급원별 최신 1행, 만료 후에도 장애 대비용으로 유지';
COMMENT ON COLUMN weather_cache.source IS 'kma 기상청, owm OpenWeatherMap';
COMMENT ON COLUMN weather_cache.grid_x IS '기상청 격자 X';
COMMENT ON COLUMN weather_cache.grid_y IS '기상청 격자 Y';
COMMENT ON COLUMN weather_cache.base_time IS '예보 발표 시각';
COMMENT ON COLUMN weather_cache.fetched_at IS '조회 시각';
COMMENT ON COLUMN weather_cache.expires_at IS '캐시 만료 시각 (조회 후 10분)';
COMMENT ON COLUMN weather_cache.payload IS '내부 날씨 스키마로 바꾼 응답 (현재 + 24시간 예보)';

COMMENT ON TABLE llm_usage IS 'AI 호출 사용량. 대화 내용은 저장하지 않음';
COMMENT ON COLUMN llm_usage.id IS '기록 ID';
COMMENT ON COLUMN llm_usage.user_id IS '사용자. 탈퇴하면 NULL';
COMMENT ON COLUMN llm_usage.purpose IS 'chat, today_outfit, tagging, gap_analysis';
COMMENT ON COLUMN llm_usage.model IS '모델 ID (예: claude-opus-5-5)';
COMMENT ON COLUMN llm_usage.chat_message_id IS '관련 채팅 메시지 (참고용, 외래 키 없음)';
COMMENT ON COLUMN llm_usage.input_tokens IS '입력 토큰 수';
COMMENT ON COLUMN llm_usage.output_tokens IS '출력 토큰 수';
COMMENT ON COLUMN llm_usage.cache_read_tokens IS '프롬프트 캐시 읽기 토큰 수';
COMMENT ON COLUMN llm_usage.cache_write_tokens IS '프롬프트 캐시 쓰기 토큰 수';
COMMENT ON COLUMN llm_usage.cost_usd IS '호출 비용 (달러)';
COMMENT ON COLUMN llm_usage.tool_call_count IS '도구 호출 수 (최대 6)';
COMMENT ON COLUMN llm_usage.first_token_ms IS '첫 토큰까지 걸린 시간 (ms)';
COMMENT ON COLUMN llm_usage.total_ms IS '전체 응답 시간 (ms)';
COMMENT ON COLUMN llm_usage.error_code IS '오류 코드';
COMMENT ON COLUMN llm_usage.created_at IS '호출 시각';

COMMENT ON TABLE push_subscriptions IS '웹 푸시 구독 (v1.1)';
COMMENT ON COLUMN push_subscriptions.id IS '구독 ID';
COMMENT ON COLUMN push_subscriptions.user_id IS '사용자';
COMMENT ON COLUMN push_subscriptions.endpoint IS '푸시 서비스 엔드포인트 (https)';
COMMENT ON COLUMN push_subscriptions.p256dh IS '메시지 암호화 공개 키';
COMMENT ON COLUMN push_subscriptions.auth_secret IS '메시지 인증 비밀값';
COMMENT ON COLUMN push_subscriptions.created_at IS '구독 시각';
COMMENT ON COLUMN push_subscriptions.last_success_at IS '마지막 발송 성공 시각';
COMMENT ON COLUMN push_subscriptions.failure_count IS '연속 발송 실패 횟수';

COMMENT ON VIEW item_wear_stats IS '아이템별 착용 횟수와 마지막 착용일 (wear_logs에서 계산)';

COMMIT;
