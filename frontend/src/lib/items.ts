// 자동 태깅 (FR-WRD-02): 올린 사진마다 POST /api/items/analyze 를 따로, 동시에 부른다.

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
