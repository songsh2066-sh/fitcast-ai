"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { postJson, PROVIDER_LABEL } from "@/lib/api";
import { useMe } from "@/lib/use-me";
import styles from "../screen.module.css";

// SCR-500 마이 (5일차: 계정 정보와 로그아웃, FR-AUTH-02). 로그인하지 않았으면 /login으로 보낸다.
export default function MyPage() {
  const router = useRouter();
  const state = useMe({ requireLogin: "/my", requireConsent: true });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function logout() {
    setBusy(true);
    setError(null);
    const r = await postJson("/api/auth/logout");
    if (r.ok || r.error.code === "UNAUTHENTICATED") {
      router.replace("/login");
    } else {
      setError(r.error.message);
      setBusy(false);
    }
  }

  return (
    <main className={styles.main}>
      <h1 className={styles.title}>마이</h1>
      {state.kind === "loading" && <div className={styles.card} aria-busy="true" />}
      {state.kind === "error" && <p className={styles.error}>{state.message}</p>}
      {state.kind === "user" && (
        <>
          <section className={styles.card} aria-labelledby="account-title">
            <h2 id="account-title" style={{ margin: 0, fontSize: 16 }}>
              계정
            </h2>
            <ul className={styles.list}>
              <li className={styles.row}>
                <span className={styles.label}>닉네임</span>
                <span>{state.me.nickname}</span>
              </li>
              <li className={styles.row}>
                <span className={styles.label}>로그인 방식</span>
                <span>{PROVIDER_LABEL[state.me.auth_provider]}</span>
              </li>
              <li className={styles.row}>
                <span className={styles.label}>가입일</span>
                <span className="num">{new Date(state.me.created_at).toLocaleDateString("ko-KR")}</span>
              </li>
              <li className={styles.row}>
                <span className={styles.label}>등록한 옷</span>
                <span className="num">{state.me.onboarding.item_count}벌</span>
              </li>
            </ul>
          </section>
          {error && (
            <p role="alert" className={styles.error}>
              {error}
            </p>
          )}
          <Link className={styles.primary} href="/closet">
            내 옷장
          </Link>
          <Link className={styles.secondary} href="/closet/add">
            옷 사진 올리기
          </Link>
          <button type="button" className={styles.secondary} onClick={logout} disabled={busy}>
            {busy ? "로그아웃하는 중" : "로그아웃"}
          </button>
        </>
      )}
    </main>
  );
}
