"use client";

import Link from "next/link";
import { useMe } from "@/lib/use-me";
import styles from "../screen.module.css";

// SCR-010 온보딩 자리. 위치 설정과 추천 설정은 11일차(FR-SET-01)에 만든다.
export default function OnboardingPage() {
  const state = useMe({ requireLogin: "/onboarding", requireConsent: true });
  return (
    <main className={styles.main}>
      <h1 className={styles.title}>{state.kind === "user" ? `${state.me.nickname}님, 환영해요` : "환영해요"}</h1>
      <p className={styles.lead}>
        다음 단계는 날씨를 볼 동네와 추위를 타는 정도를 정하는 거예요. 이 화면은 11일차에 만들어요.
      </p>
      <Link className={styles.secondary} href="/my">
        마이로 가기
      </Link>
    </main>
  );
}
