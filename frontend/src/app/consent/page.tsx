import { Suspense } from "react";
import { ConsentForm } from "./consent-form";
import styles from "../screen.module.css";

// SCR-002 첫 로그인 약관 동의 (FR-AUTH-01, NFR-13)
export default function ConsentPage() {
  return (
    <main className={styles.main}>
      <h1 className={styles.title}>시작하기 전에 동의가 필요해요</h1>
      <p className={styles.lead}>세 가지 모두 필수예요. 위치는 날씨를 조회할 동네(행정동)와 기상청 격자만 저장해요.</p>
      <Suspense fallback={<div className={styles.card} aria-busy="true" />}>
        <ConsentForm />
      </Suspense>
    </main>
  );
}
