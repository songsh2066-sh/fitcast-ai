import type { NextConfig } from "next";

// 브라우저는 같은 주소(/api/...)로 요청하고, Next.js 서버가 FastAPI로 넘긴다.
// 세션 쿠키를 같은 출처에서 쓰기 위해서다 (API 명세서 v1.1 공통 규칙).
const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8001";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND_URL}/api/:path*` }];
  },
};

export default nextConfig;
