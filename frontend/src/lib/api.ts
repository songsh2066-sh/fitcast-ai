// 백엔드 API 호출. 브라우저는 같은 도메인의 /api로 요청하고 Next.js가 FastAPI로 넘긴다 (세션 쿠키 공유).

export type ConsentRequirement = { type: "terms" | "privacy" | "location"; version: string; required: boolean; url: string };

export type Me = {
  id: string;
  nickname: string;
  auth_provider: "kakao" | "google" | "demo";
  is_demo: boolean;
  email: string | null;
  demo_expires_at: string | null;
  created_at: string;
  onboarding: { pending_consents: ConsentRequirement[]; has_preferences: boolean; item_count: number };
};

export type ApiError = { code: string; message: string; details: Record<string, unknown> | null; request_id: string };

export type MeResult = { kind: "user"; me: Me } | { kind: "anon" } | { kind: "error"; message: string };

export async function fetchMe(): Promise<MeResult> {
  try {
    const res = await fetch("/api/me", { cache: "no-store" });
    if (res.status === 401) return { kind: "anon" };
    if (!res.ok) {
      const body = (await res.json().catch(() => ({}))) as Partial<ApiError>;
      return { kind: "error", message: body.message ?? `백엔드 응답을 이해하지 못했어요 (HTTP ${res.status}). 백엔드 주소와 실행 상태를 확인해 주세요.` };
    }
    return { kind: "user", me: (await res.json()) as Me };
  } catch {
    return { kind: "error", message: "서버에 연결하지 못했어요. 잠시 후 다시 시도해 주세요." };
  }
}

export async function postJson(path: string, body?: unknown): Promise<{ ok: true } | { ok: false; error: ApiError }> {
  const res = await fetch(path, {
    method: "POST",
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (res.ok) return { ok: true };
  try {
    return { ok: false, error: (await res.json()) as ApiError };
  } catch {
    return { ok: false, error: { code: "INTERNAL_ERROR", message: "문제가 생겼어요. 잠시 후 다시 시도해 주세요.", details: null, request_id: "" } };
  }
}

export const PROVIDER_LABEL: Record<Me["auth_provider"], string> = { kakao: "카카오", google: "구글", demo: "체험" };
