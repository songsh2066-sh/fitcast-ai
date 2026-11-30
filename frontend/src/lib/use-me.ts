"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { fetchMe, type MeResult } from "./api";

type Options = {
  /** 로그인하지 않았으면 /login으로 보낸다 (보호 화면, FR-AUTH-02). 값은 로그인 후 돌아올 경로. */
  requireLogin?: string;
  /** 필수 약관에 아직 동의하지 않았으면 /consent로 보낸다. */
  requireConsent?: boolean;
};

export function useMe({ requireLogin, requireConsent }: Options = {}) {
  const router = useRouter();
  const [state, setState] = useState<MeResult | { kind: "loading" }>({ kind: "loading" });

  useEffect(() => {
    let alive = true;
    fetchMe().then((r) => {
      if (!alive) return;
      if (r.kind === "anon" && requireLogin) {
        router.replace(`/login?next=${encodeURIComponent(requireLogin)}`);
        return;
      }
      if (r.kind === "user" && requireConsent && r.me.onboarding.pending_consents.some((c) => c.required)) {
        router.replace(`/consent?next=${encodeURIComponent(requireLogin ?? "/")}`);
        return;
      }
      setState(r);
    });
    return () => {
      alive = false;
    };
  }, [router, requireLogin, requireConsent]);

  return state;
}
