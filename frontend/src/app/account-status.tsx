"use client";

import Link from "next/link";
import { PROVIDER_LABEL } from "@/lib/api";
import { useMe } from "@/lib/use-me";
import styles from "./page.module.css";

// 첫 화면의 로그인 상태 (5일차 확인용). 17일차에 SCR-001 랜딩으로 바뀐다.
export function AccountStatus() {
  const state = useMe();
  return (
    <section className={styles.card} aria-labelledby="account-title" aria-busy={state.kind === "loading"}>
      <h2 id="account-title" className={styles.cardTitle}>
        로그인
      </h2>
      {state.kind === "loading" && <p className={styles.hint}>확인 중</p>}
      {state.kind === "error" && <p className={styles.hint}>{state.message}</p>}
      {state.kind === "anon" && (
        <div className={styles.row}>
          <span>로그인하지 않았어요</span>
          <Link className={styles.action} href="/login">
            로그인
          </Link>
        </div>
      )}
      {state.kind === "user" && (
        <div className={styles.row}>
          <span>
            {state.me.nickname}님 ({PROVIDER_LABEL[state.me.auth_provider]})
          </span>
          <Link className={styles.action} href="/my">
            마이
          </Link>
        </div>
      )}
    </section>
  );
}
