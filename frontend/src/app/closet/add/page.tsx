"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import type { ApiError } from "@/lib/api";
import { analyzeUpload, CATEGORY_LABEL, FIELD_LABEL, SUBCATEGORY_LABEL, type AnalyzeResult } from "@/lib/items";
import { contentTypeOf, MAX_BYTES, MAX_FILES, putFile, type Ticket } from "@/lib/upload";
import { useMe } from "@/lib/use-me";
import screen from "../../screen.module.css";
import styles from "./add.module.css";

// SCR-210 촬영·업로드 (FR-WRD-01). 사진을 고르면 바로 올리고, 서버가 만든 WebP 썸네일을 보여 준다.
// 올라간 사진은 바로 자동 태깅(FR-WRD-02, 7일차)을 요청해 결과를 보여 준다. 확인·저장 화면(SCR-211)은 8일차.

type Status = "waiting" | "uploading" | "done" | "failed";
type Analysis = { state: "analyzing" } | { state: "done"; result: AnalyzeResult } | { state: "failed"; message: string; retryable: boolean };
type Entry = {
  id: string;
  file: File;
  type: string;
  status: Status;
  progress: number;
  localUrl: string | null;
  thumbUrl: string | null;
  message: string | null;
  retryable: boolean;
  uploadKey: string | null;
  analysis: Analysis | null;
};

const STATUS_LABEL: Record<Status, string> = { waiting: "대기", uploading: "올리는 중", done: "완료", failed: "실패" };

export default function AddClothesPage() {
  const me = useMe({ requireLogin: "/closet/add", requireConsent: true });
  const [entries, setEntries] = useState<Entry[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const cameraRef = useRef<HTMLInputElement>(null);
  const albumRef = useRef<HTMLInputElement>(null);

  const patch = (id: string, p: Partial<Entry>) => setEntries((xs) => xs.map((e) => (e.id === id ? { ...e, ...p } : e)));

  async function requestTickets(list: Entry[]): Promise<Ticket[] | ApiError> {
    const res = await fetch("/api/items/uploads", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ files: list.map((e) => ({ content_type: e.type, size_bytes: e.file.size })) }),
    });
    const body = await res.json().catch(() => ({}));
    return res.ok ? (body as { uploads: Ticket[] }).uploads : (body as ApiError);
  }

  async function upload(list: Entry[]) {
    list.forEach((e) => patch(e.id, { status: "uploading", progress: 0, message: null }));
    const tickets = await requestTickets(list);
    if (!Array.isArray(tickets)) {
      list.forEach((e) => patch(e.id, { status: "failed", message: tickets.message ?? "올리지 못했어요.", retryable: tickets.code !== "DAILY_LIMIT_REACHED" }));
      return;
    }
    await Promise.all(
      list.map(async (e, i) => {
        const r = await putFile(tickets[i], e.file, (ratio) => patch(e.id, { progress: ratio }));
        if (!r.ok) {
          patch(e.id, { status: "failed", message: r.message, retryable: r.retryable });
          return;
        }
        patch(e.id, { status: "done", progress: 1, thumbUrl: r.thumbUrl, uploadKey: tickets[i].upload_key });
        await analyze(e.id, tickets[i].upload_key); // 사진마다 따로, 동시에 분석한다
      }),
    );
  }

  async function analyze(id: string, uploadKey: string) {
    patch(id, { analysis: { state: "analyzing" } });
    const r = await analyzeUpload(uploadKey);
    patch(id, { analysis: r.ok ? { state: "done", result: r.result } : { state: "failed", message: r.message, retryable: r.retryable } });
  }

  function onPick(files: FileList | null) {
    if (!files || files.length === 0) return;
    const picked = Array.from(files);
    const room = MAX_FILES - entries.filter((e) => e.status !== "failed").length;
    const messages: string[] = [];
    if (room <= 0) messages.push(`한 번에 ${MAX_FILES}장까지 올릴 수 있어요. 목록에서 사진을 빼고 다시 골라 주세요.`);
    else if (picked.length > room) messages.push(`한 번에 ${MAX_FILES}장까지 올릴 수 있어요. 앞의 ${room}장만 올릴게요.`);
    const accepted: Entry[] = [];
    for (const file of picked.slice(0, Math.max(room, 0))) {
      const type = contentTypeOf(file);
      if (!type) {
        messages.push(`${file.name}: JPEG, PNG, HEIC, WebP 사진만 올릴 수 있어요.`);
        continue;
      }
      if (file.size > MAX_BYTES) {
        messages.push(`${file.name}: 10MB 이하 사진만 올릴 수 있어요.`);
        continue;
      }
      accepted.push({
        id: crypto.randomUUID(),
        file,
        type,
        status: "waiting",
        progress: 0,
        localUrl: type === "image/heic" ? null : URL.createObjectURL(file), // HEIC는 대부분의 브라우저가 못 보여 준다
        thumbUrl: null,
        message: null,
        retryable: false,
        uploadKey: null,
        analysis: null,
      });
    }
    setNotice(messages.length ? messages.join(" ") : null);
    if (accepted.length) {
      setEntries((xs) => [...xs, ...accepted]);
      void upload(accepted);
    }
    if (cameraRef.current) cameraRef.current.value = "";
    if (albumRef.current) albumRef.current.value = "";
  }

  function remove(id: string) {
    setEntries((xs) => {
      const e = xs.find((x) => x.id === id);
      if (e?.localUrl) URL.revokeObjectURL(e.localUrl);
      return xs.filter((x) => x.id !== id);
    });
  }

  const done = entries.filter((e) => e.status === "done").length;
  const busy = entries.some((e) => e.status === "uploading");

  if (me.kind !== "user") {
    return (
      <main className={screen.main}>
        <div className={screen.card} aria-busy="true" />
      </main>
    );
  }

  return (
    <main className={screen.main}>
      <div className={styles.top}>
        <Link href="/my" className={styles.back} aria-label="마이로 돌아가기">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M15 5l-7 7 7 7" />
          </svg>
        </Link>
        <h1 className={screen.title}>옷 사진 올리기</h1>
      </div>
      <p className={screen.lead}>옷 한 벌이 잘 보이게 찍어 주세요. 한 번에 {MAX_FILES}장, 장당 10MB까지 올릴 수 있어요.</p>

      <div className={styles.pickers}>
        <label className={screen.primary}>
          사진 촬영
          <input ref={cameraRef} className={styles.hidden} type="file" accept="image/*" capture="environment" onChange={(e) => onPick(e.target.files)} />
        </label>
        <label className={screen.secondary}>
          앨범에서 선택
          <input ref={albumRef} className={styles.hidden} type="file" accept="image/jpeg,image/png,image/heic,image/webp,.heic,.heif" multiple onChange={(e) => onPick(e.target.files)} />
        </label>
      </div>

      {notice && (
        <p role="alert" className={screen.error}>
          {notice}
        </p>
      )}

      {entries.length > 0 && (
        <section aria-labelledby="list-title" className={styles.listWrap}>
          <h2 id="list-title" className={styles.listTitle}>
            올린 사진 <span className="num">{done}</span> / <span className="num">{entries.length}</span>
          </h2>
          <ul className={styles.grid} aria-live="polite">
            {entries.map((e) => (
              <li key={e.id} className={styles.tile}>
                <div className={styles.thumb}>
                  {e.thumbUrl || e.localUrl ? (
                    // eslint-disable-next-line @next/next/no-img-element -- 서명 URL과 blob URL이라 next/image 최적화를 쓰지 않는다
                    <img src={e.thumbUrl ?? e.localUrl ?? ""} alt={e.file.name} />
                  ) : (
                    <span className={styles.heic}>HEIC</span>
                  )}
                  {e.status === "uploading" && (
                    <span className={styles.progress} style={{ width: `${Math.round(e.progress * 100)}%` }} aria-hidden="true" />
                  )}
                </div>
                <div className={styles.meta}>
                  <span className={styles[e.status]}>
                    {STATUS_LABEL[e.status]}
                    {e.status === "uploading" && ` ${Math.round(e.progress * 100)}%`}
                  </span>
                  {e.status === "failed" && e.retryable && (
                    <button type="button" className={styles.link} onClick={() => void upload([e])}>
                      다시 시도
                    </button>
                  )}
                  {e.status !== "uploading" && (
                    <button type="button" className={styles.link} onClick={() => remove(e.id)} aria-label={`${e.file.name} 목록에서 빼기`}>
                      빼기
                    </button>
                  )}
                </div>
                {e.message && <p className={styles.msg}>{e.message}</p>}
                {e.analysis && <AnalysisView analysis={e.analysis} onRetry={() => e.uploadKey && void analyze(e.id, e.uploadKey)} />}
              </li>
            ))}
          </ul>
          <p className={screen.muted}>
            {busy
              ? "올리는 중이에요. 화면을 닫지 말아 주세요."
              : "올린 사진은 서버가 WebP 원본·화면용·썸네일로 바꿔 보관해요. 촬영 위치 같은 사진 정보(EXIF)는 지워요. AI가 읽은 옷 정보는 다음 단계(확인·저장)에서 고칠 수 있어요."}
          </p>
        </section>
      )}
    </main>
  );
}

function AnalysisView({ analysis, onRetry }: { analysis: Analysis; onRetry: () => void }) {
  if (analysis.state === "analyzing") {
    return (
      <p className={styles.analyzing} aria-live="polite">
        옷 정보를 읽는 중…
      </p>
    );
  }
  if (analysis.state === "failed") {
    return (
      <p className={styles.msg}>
        {analysis.message}{" "}
        {analysis.retryable && (
          <button type="button" className={styles.link} onClick={onRetry}>
            다시 읽기
          </button>
        )}
      </p>
    );
  }
  const r = analysis.result;
  if (!r.is_clothing || !r.suggestion) return <p className={styles.msg}>옷을 찾지 못했어요. 옷이 잘 보이게 다시 찍어 주세요.</p>;
  const s = r.suggestion;
  return (
    <div className={styles.tag}>
      <strong className={styles.tagName}>{s.name}</strong>
      <span className={styles.tagMeta}>
        {CATEGORY_LABEL[s.category]} · {SUBCATEGORY_LABEL[s.subcategory]}
        {r.warmth !== null && <> · 보온 {r.warmth}</>}
      </span>
      {r.needs_review.length > 0 && <span className={styles.review}>확인 필요: {r.needs_review.map((f) => FIELD_LABEL[f] ?? f).join(", ")}</span>}
      {r.multiple_items && <span className={styles.review}>여러 벌이 보여요. 한 벌씩 찍으면 더 정확해요.</span>}
      {r.possible_duplicates.length > 0 && <span className={styles.review}>이미 등록한 옷과 비슷해요: {r.possible_duplicates[0].name}</span>}
    </div>
  );
}
