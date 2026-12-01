// 자동 태깅 (FR-WRD-02): 올린 사진마다 POST /api/items/analyze 를 따로, 동시에 부른다.
// 확인·수정 후 저장 (FR-WRD-03): POST /api/items. id는 화면이 만들어 다시 보내도 두 번 저장되지 않는다.

import type { ApiError } from "./api";

export type ItemAttributes = {
  name: string;
  category: string;
  subcategory: string;
  color_primary: string;
  color_secondary: string | null;
  thickness: string;
  seasons: string[];
  styles: string[];
  material: string | null;
  waterproof: boolean;
  windproof: boolean;
};

export type AnalyzeResult = {
  upload_key: string;
  is_clothing: boolean;
  multiple_items: boolean;
  suggestion: ItemAttributes | null;
  warmth: number | null;
  confidence: Record<string, number>;
  needs_review: string[];
  possible_duplicates: { id: string; name: string; thumb_url: string }[];
  preview_url: string;
};

export const CATEGORY_LABEL: Record<string, string> = { outer: "아우터", top: "상의", bottom: "하의", dress: "원피스", shoes: "신발", accessory: "액세서리" };

export const SUBCATEGORY_LABEL: Record<string, string> = {
  padding: "패딩", wool_coat: "울 코트", mustang: "무스탕", trench_coat: "트렌치코트", jacket: "자켓", jumper: "점퍼",
  windbreaker: "바람막이", cardigan: "가디건", knit: "니트", sweatshirt: "맨투맨", hoodie: "후드", long_sleeve_tee: "긴팔 티",
  shirt: "셔츠", short_sleeve_tee: "반팔", sleeveless: "민소매", jeans: "청바지", slacks: "슬랙스", cotton_pants: "면바지",
  shorts: "반바지", skirt: "스커트", long_sleeve_dress: "긴팔 원피스", short_sleeve_dress: "반팔·민소매 원피스", boots: "부츠",
  sneakers: "운동화", dress_shoes: "구두·로퍼", sandals: "샌들·슬리퍼", muffler: "목도리·머플러", gloves: "장갑", hat: "모자",
  bag: "가방", accessory_etc: "기타 액세서리",
};

export const FIELD_LABEL: Record<string, string> = {
  category: "종류", subcategory: "세부 종류", color_primary: "색", thickness: "두께", seasons: "계절", material: "소재",
};

// 세부 종류 → [대분류, 보온 지수 기본값]. db/schema.sql의 clothing_subcategories와 같다.
export const SUBCATEGORY_INFO: Record<string, [string, number]> = {
  padding: ["outer", 5], wool_coat: ["outer", 4], mustang: ["outer", 4], trench_coat: ["outer", 3], jacket: ["outer", 3],
  jumper: ["outer", 3], windbreaker: ["outer", 2], cardigan: ["outer", 2], knit: ["top", 3], sweatshirt: ["top", 3],
  hoodie: ["top", 3], long_sleeve_tee: ["top", 2], shirt: ["top", 2], short_sleeve_tee: ["top", 1], sleeveless: ["top", 1],
  jeans: ["bottom", 3], slacks: ["bottom", 2], cotton_pants: ["bottom", 2], shorts: ["bottom", 1], skirt: ["bottom", 1],
  long_sleeve_dress: ["dress", 2], short_sleeve_dress: ["dress", 1], boots: ["shoes", 4], sneakers: ["shoes", 2],
  dress_shoes: ["shoes", 2], sandals: ["shoes", 1], muffler: ["accessory", 4], gloves: ["accessory", 4], hat: ["accessory", 2],
  bag: ["accessory", 1], accessory_etc: ["accessory", 1],
};

export const COLOR_LABEL: Record<string, string> = {
  black: "검정", white: "흰색", ivory: "아이보리", gray: "회색", beige: "베이지", brown: "갈색", khaki: "카키", navy: "네이비",
  blue: "파랑", sky_blue: "하늘색", green: "초록", red: "빨강", pink: "분홍", orange: "주황", yellow: "노랑", purple: "보라",
};
export const COLOR_HEX: Record<string, string> = {
  black: "#1b1b1b", white: "#ffffff", ivory: "#f6f0dc", gray: "#8e949c", beige: "#d8c3a0", brown: "#7a4e2d", khaki: "#7c7651",
  navy: "#1f2f5c", blue: "#2f62c8", sky_blue: "#8cc3ea", green: "#2f7d4a", red: "#c4302b", pink: "#ee9bb5", orange: "#e8792b",
  yellow: "#f1c83b", purple: "#7d55b0",
};
export const THICKNESS_LABEL: Record<string, string> = { thin: "얇음", medium: "보통", thick: "두꺼움" };
export const SEASON_LABEL: Record<string, string> = { spring: "봄", summer: "여름", fall: "가을", winter: "겨울" };
export const STYLE_LABEL: Record<string, string> = {
  casual: "캐주얼", minimal: "미니멀", street: "스트리트", formal: "포멀", sporty: "스포티", classic: "클래식",
};

/** 보온 지수 = clamp(세부 종류 기본값 + 두께 보정(얇음 -1, 보통 0, 두꺼움 +1), 1, 5). 서버와 같은 계산. */
export function warmthOf(subcategory: string, thickness: string): number {
  const base = SUBCATEGORY_INFO[subcategory]?.[1] ?? 2;
  const adj = thickness === "thin" ? -1 : thickness === "thick" ? 1 : 0;
  return Math.max(1, Math.min(5, base + adj));
}

export type ItemCreate = ItemAttributes & {
  id: string;
  upload_key: string;
  warmth: number | null;
  ai_confidence: Record<string, number> | null;
  edited_fields: string[];
};

export type SaveOutcome = { ok: true } | { ok: false; message: string };

export async function saveItem(body: ItemCreate): Promise<SaveOutcome> {
  try {
    const res = await fetch("/api/items", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(20000),
    });
    if (res.ok) return { ok: true }; // 201 새로 저장, 200 이미 저장됨(재시도) 모두 성공
    const err = (await res.json().catch(() => ({}))) as Partial<ApiError>;
    return { ok: false, message: err.message ?? "저장하지 못했어요. 다시 시도해 주세요." };
  } catch {
    return { ok: false, message: "연결이 끊겼어요. 다시 시도해 주세요." };
  }
}

export type AnalyzeOutcome = { ok: true; result: AnalyzeResult } | { ok: false; message: string; retryable: boolean };

export async function analyzeUpload(uploadKey: string): Promise<AnalyzeOutcome> {
  try {
    // 모델 응답(장당 p95 8초 목표)과 재분석까지 기다린다. 40초가 넘으면 실패로 보여 주고 다시 시도하게 한다.
    const res = await fetch("/api/items/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ upload_key: uploadKey }),
      signal: AbortSignal.timeout(40000),
    });
    const body = await res.json().catch(() => ({}));
    if (res.ok) return { ok: true, result: body as AnalyzeResult };
    const err = body as Partial<ApiError>;
    return { ok: false, message: err.message ?? "옷 정보를 읽지 못했어요.", retryable: err.code !== "AI_BUDGET_EXCEEDED" && err.code !== "UPLOAD_NOT_FOUND" };
  } catch {
    return { ok: false, message: "응답이 늦어지고 있어요. 다시 시도해 주세요.", retryable: true };
  }
}

// --- 옷장 (FR-WRD-04·05, 9일차) ------------------------------------------------

export type Item = ItemAttributes & {
  id: string;
  subcategory_name: string;
  warmth: number;
  warmth_is_manual: boolean;
  image: { thumb_url: string; display_url: string; expires_at: string | null };
  status: "active" | "laundry" | "deleted";
  deleted_at: string | null;
  restorable_until: string | null;
  is_virtual: boolean;
  wear_count: number;
  last_worn_date: string | null;
  created_at: string;
};

export type ItemCounts = { all: number; top: number; bottom: number; outer: number; dress: number; shoes: number; accessory: number };
export type ItemList = { items: Item[]; next_cursor: string | null; counts: ItemCounts };
export type ItemQuery = { category?: string; season?: string[]; color?: string[]; q?: string; sort?: string; status?: string; cursor?: string };

export type Result<T> = { ok: true; data: T } | { ok: false; status: number; message: string };

async function call<T>(path: string, init?: RequestInit): Promise<Result<T>> {
  try {
    const res = await fetch(path, { cache: "no-store", ...init, signal: AbortSignal.timeout(15000) });
    if (res.ok) return { ok: true, data: (res.status === 204 ? null : await res.json()) as T };
    const err = (await res.json().catch(() => ({}))) as Partial<ApiError>;
    return { ok: false, status: res.status, message: err.message ?? "요청을 처리하지 못했어요. 다시 시도해 주세요." };
  } catch {
    return { ok: false, status: 0, message: "서버가 응답하지 않아요. 잠시 뒤 다시 시도해 주세요." };
  }
}

const JSON_HEADERS = { "Content-Type": "application/json" };

export function listItems(query: ItemQuery): Promise<Result<ItemList>> {
  const p = new URLSearchParams();
  Object.entries(query).forEach(([k, v]) => {
    if (Array.isArray(v)) v.forEach((x) => p.append(k, x));
    else if (v) p.set(k, v);
  });
  return call<ItemList>(`/api/items?${p.toString()}`);
}

export const getItem = (id: string) => call<Item>(`/api/items/${id}`);
export const updateItem = (id: string, body: Partial<ItemAttributes> & { warmth?: number | null }) =>
  call<Item>(`/api/items/${id}`, { method: "PATCH", headers: JSON_HEADERS, body: JSON.stringify(body) });
export const deleteItem = (id: string) => call<null>(`/api/items/${id}`, { method: "DELETE" });
export const restoreItem = (id: string) => call<Item>(`/api/items/${id}/restore`, { method: "POST" });
