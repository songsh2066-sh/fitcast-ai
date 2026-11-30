"use client";

import { useEffect, useState } from "react";
import styles from "./page.module.css";

type Health = { status: "ok" | "degraded"; version: string; db: "ok" | "error" };
type State = { kind: "loading" } | { kind: "done"; health: Health } | { kind: "down" };

export function HealthStatus() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(new DOMException("timeout", "TimeoutError")), 8000); // 백엔드가 멈춰 있을 때
    fetch("/api/health", { signal: ctrl.signal, cache: "no-store" })
      .then(async (res) => {
        const body = (await res.json()) as Partial<Health>;
        // FitCast 백엔드의 응답인지 확인한다 (같은 포트에 다른 프로그램이 떠 있으면 형식이 다르다)
        if (typeof body.version !== "string" || (body.db !== "ok" && body.db !== "error")) throw new Error("unexpected");
        setState({ kind: "done", health: body as Health });
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setState({ kind: "down" });
      })
      .finally(() => clearTimeout(timer));
    return () => {
      clearTimeout(timer);
      ctrl.abort();
    };
  }, []);

  const rows: { label: string; ok: boolean | null; text: string }[] = [
    { label: "프론트엔드 (Next.js)", ok: true, text: "실행 중" },
    {
      label: "백엔드 (FastAPI)",
      ok: state.kind === "loading" ? null : state.kind === "done",
      text: state.kind === "loading" ? "확인 중" : state.kind === "done" ? `API v${state.health.version}` : "연결 안 됨",
    },
    {
      label: "DB (PostgreSQL)",
      ok: state.kind === "loading" ? null : state.kind === "done" && state.health.db === "ok",
      text:
        state.kind === "loading"
          ? "확인 중"
          : state.kind === "done" && state.health.db === "ok"
            ? "연결됨"
            : "연결 안 됨",
    },
  ];

  return (
    <section className={styles.card} aria-labelledby="health-title" aria-busy={state.kind === "loading"}>
      <h2 id="health-title" className={styles.cardTitle}>
        연결 상태
      </h2>
      <ul className={styles.list}>
        {rows.map((r) => (
          <li key={r.label} className={styles.row}>
            <span>{r.label}</span>
            <span className={r.ok === null ? styles.pending : r.ok ? styles.ok : styles.bad}>{r.text}</span>
          </li>
        ))}
      </ul>
      {state.kind === "down" && (
        <p className={styles.hint}>
          백엔드를 먼저 실행하세요: <code>cd backend && uvicorn app.main:app --reload</code>
        </p>
      )}
    </section>
  );
}
