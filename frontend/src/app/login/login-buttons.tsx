import styles from "./login.module.css";

const ERRORS: Record<string, string> = {
  cancelled: "로그인을 취소했어요. 다시 시도해 주세요.",
  state_mismatch: "로그인 시간이 지났거나 다른 창에서 시작됐어요. 버튼을 다시 눌러 주세요.",
  provider_error: "로그인 서버와 연결하지 못했어요. 잠시 후 다시 시도해 주세요.",
  provider_unavailable: "지금은 이 방법으로 로그인할 수 없어요. 다른 방법을 써 주세요.",
};

// 로그인 버튼 (훅 없음: 주소의 next·error를 읽기 전에도 바로 보이도록 Suspense 대체 화면에서도 쓴다)
export function LoginButtons({ next, error }: { next?: string | null; error?: string | null }) {
  const q = next ? `?next=${encodeURIComponent(next)}` : "";
  return (
    <div className={styles.panel}>
      {error && (
        <p role="alert" className={styles.error}>
          {ERRORS[error] ?? ERRORS.provider_error}
        </p>
      )}
      <a className={styles.kakao} href={`/api/auth/kakao/login${q}`}>
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M12 3C6.5 3 2 6.6 2 11c0 2.8 1.9 5.3 4.7 6.7l-1 3.6c-.1.4.3.7.6.5l4.3-2.8c.5.1 1 .1 1.4.1 5.5 0 10-3.6 10-8S17.5 3 12 3z" fill="#000" />
        </svg>
        카카오로 계속하기
      </a>
      <a className={styles.google} href={`/api/auth/google/login${q}`}>
        <svg width="20" height="20" viewBox="0 0 48 48" aria-hidden="true">
          <path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.6 5.4 2.7 13.2l7.9 6.2C12.5 13.6 17.8 9.5 24 9.5z" />
          <path fill="#4285F4" d="M46.1 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.4c-.5 2.9-2.2 5.3-4.6 6.9l7.4 5.7c4.3-4 6.9-9.9 6.9-17.1z" />
          <path fill="#FBBC05" d="M10.5 28.6c-.5-1.4-.8-3-.8-4.6s.3-3.2.8-4.6l-7.9-6.2C1 16.4 0 20.1 0 24s1 7.6 2.7 10.8l7.8-6.2z" />
          <path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.4-5.7c-2.1 1.4-4.8 2.3-8.5 2.3-6.2 0-11.5-4.1-13.4-9.8l-7.9 6.1C6.6 42.6 14.6 48 24 48z" />
        </svg>
        Google로 계속하기
      </a>
      <p className={styles.note}>
        이메일과 비밀번호는 받지 않아요. 카카오·구글이 알려 주는 고유 번호와 닉네임만 저장해요.
      </p>
    </div>
  );
}
