"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { postJson, type ConsentRequirement } from "@/lib/api";
import { useMe } from "@/lib/use-me";
import styles from "../screen.module.css";

const LABEL: Record<ConsentRequirement["type"], string> = {
  terms: "이용약관",
  privacy: "개인정보 처리방침",
  location: "위치정보 이용",
};

export function ConsentForm() {
  const router = useRouter();
  const params = useSearchParams();
  const rawNext = params.get("next");
  const next = rawNext && /^\/(?![/\\])/.test(rawNext) ? rawNext : "/";
  const state = useMe({ requireLogin: "/consent" });
  const [checked, setChecked] = useState<Record<string, boolean>>({});
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const done = state.kind === "user" && state.me.onboarding.pending_consents.length === 0;
  const doneTarget = state.kind === "user" && state.me.onboarding.has_preferences ? next : "/onboarding";

  useEffect(() => {
    if (done) router.replace(doneTarget); // 이미 모두 동의했으면 다음 화면으로
  }, [done, doneTarget, router]);

  if (state.kind === "loading" || done) return <div className={styles.card} aria-busy="true" />;
  if (state.kind !== "user") return <p className={styles.error}>{state.kind === "error" ? state.message : "다시 로그인해 주세요."}</p>;

  const me = state.me;
  const pending = me.onboarding.pending_consents;
  const afterConsent = doneTarget;
  const allChecked = pending.every((c) => checked[c.type]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!allChecked || sending) return;
    setSending(true);
    setError(null);
    const r = await postJson("/api/me/consents", { consents: pending.map((c) => ({ type: c.type, version: c.version })) });
    if (r.ok) {
      router.replace(afterConsent);
    } else {
      setError(r.error.message);
      setSending(false);
    }
  }

  return (
    <form className={styles.card} onSubmit={submit}>
      <label className={styles.checkAll}>
        <input
          type="checkbox"
          checked={allChecked}
          onChange={(e) => setChecked(Object.fromEntries(pending.map((c) => [c.type, e.target.checked])))}
        />
        모두 동의
      </label>
      <ul className={styles.list}>
        {pending.map((c) => (
          <li key={c.type} className={styles.row}>
            <label className={styles.check}>
              <input
                type="checkbox"
                checked={!!checked[c.type]}
                onChange={(e) => setChecked({ ...checked, [c.type]: e.target.checked })}
              />
              {LABEL[c.type]} <span className={styles.muted}>(필수, {c.version})</span>
            </label>
          </li>
        ))}
      </ul>
      <p className={styles.muted}>약관 본문은 공개 데모 전(30일차)에 확정해 이 자리에서 볼 수 있게 해요.</p>
      {error && <p role="alert" className={styles.error}>{error}</p>}
      <button type="submit" className={styles.primary} disabled={!allChecked || sending}>
        {sending ? "저장하는 중" : "동의하고 시작하기"}
      </button>
    </form>
  );
}
