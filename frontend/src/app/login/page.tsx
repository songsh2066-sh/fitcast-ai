import { Suspense } from "react";
import { LoginButtons } from "./login-buttons";
import styles from "./login.module.css";

// 앱 안의 경로만 돌아갈 곳으로 받는다 (백엔드도 같은 규칙으로 다시 검사).
function safeNext(raw: unknown): string | null {
  return typeof raw === "string" && /^\/(?![/\\])/.test(raw) ? raw : null;
}

// 주소의 next·error는 요청마다 서버에서 읽어 버튼 주소에 바로 넣는다 (화면이 뜨자마자 눌러도 돌아갈 곳이 유지됨).
async function Panel({ searchParams }: { searchParams: PageProps<"/login">["searchParams"] }) {
  const sp = await searchParams;
  const error = typeof sp.error === "string" ? sp.error : null;
  return <LoginButtons next={safeNext(sp.next)} error={error} />;
}

// SCR-002 로그인 (FR-AUTH-01). 카카오·구글만 제공하고 이메일 가입은 없다.
export default function LoginPage(props: PageProps<"/login">) {
  return (
    <main className={styles.main}>
      <div className={styles.brand}>
        <svg width="34" height="42" viewBox="0 0 30 38" aria-hidden="true">
          <path d="M15 1 L28 10 V35 H2 V10 Z" fill="var(--denim)" />
          <circle cx="15" cy="11" r="3.2" fill="var(--paper)" />
          <path d="M6 16 V31 H24 V16" fill="none" stroke="var(--stitch)" strokeWidth="1.4" strokeDasharray="3 2.4" />
        </svg>
        <span className={styles.wordmark}>FitCast</span>
      </div>
      <h1 className={styles.title}>내 체감에 맞춰 배우는 날씨 코디</h1>
      <p className={styles.lead}>오늘 날씨와 내 옷장으로 입을 옷을 골라 드려요. 처음이라면 로그인하면 바로 시작돼요.</p>
      <Suspense fallback={<LoginButtons />}>
        <Panel searchParams={props.searchParams} />
      </Suspense>
    </main>
  );
}
