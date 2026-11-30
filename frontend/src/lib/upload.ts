// 사진 업로드 (FR-WRD-01): 업로드 URL 발급 → 파일 PUT (진행률) → 서버가 WebP 원본·썸네일 생성.

export const MAX_FILES = 10;
export const MAX_BYTES = 10 * 1024 * 1024;
const TYPES: Record<string, string> = { jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png", heic: "image/heic", heif: "image/heic", webp: "image/webp" };

export type Ticket = { upload_key: string; upload_url: string; method: "PUT"; headers: Record<string, string>; expires_at: string };
export type PutResult = { ok: true; thumbUrl: string | null } | { ok: false; message: string; retryable: boolean };

/** 브라우저가 형식을 비워 주는 경우(윈도우의 HEIC 등)는 확장자로 판단한다. 지원하지 않으면 null. */
export function contentTypeOf(file: File): string | null {
  if (Object.values(TYPES).includes(file.type)) return file.type;
  if (file.type === "image/heif") return "image/heic";
  const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
  return TYPES[ext] ?? null;
}

const PUT_ERRORS: Record<number, string> = {
  403: "업로드 시간이 지났어요. 다시 시도해 주세요.",
  413: "10MB 이하 사진만 올릴 수 있어요.",
  415: "JPEG, PNG, HEIC, WebP 사진만 올릴 수 있어요.",
  422: "사진을 읽을 수 없어요. 다른 사진을 올려 주세요.",
  429: "오늘 올릴 수 있는 사진(100장)을 모두 올렸어요.",
};

export function putFile(ticket: Ticket, file: File, onProgress: (ratio: number) => void): Promise<PutResult> {
  return new Promise((resolve) => {
    const xhr = new XMLHttpRequest(); // fetch는 업로드 진행률을 주지 않아 XHR을 쓴다
    xhr.open("PUT", ticket.upload_url);
    Object.entries(ticket.headers).forEach(([k, v]) => xhr.setRequestHeader(k, v));
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(e.loaded / e.total);
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        let thumbUrl: string | null = null;
        try {
          thumbUrl = (JSON.parse(xhr.responseText) as { thumb_url?: string }).thumb_url ?? null;
        } catch {
          /* S3 같은 저장소는 빈 응답을 준다 */
        }
        resolve({ ok: true, thumbUrl });
      } else {
        resolve({ ok: false, message: PUT_ERRORS[xhr.status] ?? "올리지 못했어요. 다시 시도해 주세요.", retryable: xhr.status === 403 || xhr.status >= 500 });
      }
    };
    xhr.onerror = () => resolve({ ok: false, message: "연결이 끊겼어요. 다시 시도해 주세요.", retryable: true });
    xhr.send(file);
  });
}
