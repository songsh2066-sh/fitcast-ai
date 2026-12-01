import { AccountStatus } from "./account-status";
import { HealthStatus } from "./health-status";
import styles from "./page.module.css";

// 4일차 첫 화면: 프론트엔드 → 백엔드 → DB 연결 확인용.
// SCR-001 랜딩은 17일차(데모 샘플 옷장과 랜딩)에 이 자리를 바꾼다.
export default function Home() {
  return (
    <main className={styles.main}>
      <p className={styles.eyebrow}>FitCast AI 개발 7일차</p>
      <h1 className={styles.title}>추위를 타는 사람을 위한, 내 체감에 맞춰 배우는 날씨 코디</h1>
      <p className={styles.lead}>
        오늘 날씨와 내 옷장을 근거로 입을 옷을 골라 주는 대화형 AI 스타일리스트입니다. 지금은 개발 환경 연결과
        로그인 상태를 보여 줍니다.
      </p>
      <div className={styles.stack}>
        <AccountStatus />
        <HealthStatus />
      </div>
    </main>
  );
}
