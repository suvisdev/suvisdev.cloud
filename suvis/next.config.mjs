/** @type {import('next').NextConfig} */
const nextConfig = {
  typescript: {
    ignoreBuildErrors: true,
  },
  images: {
    unoptimized: true,
    remotePatterns: [
      { protocol: "https", hostname: "images.unsplash.com", pathname: "/**" },
      { protocol: "https", hostname: "image.tmdb.org", pathname: "/**" },
    ],
  },
  // news.suvisdev.cloud(같은 Vercel 프로젝트에 붙인 서브도메인)의 첫 화면을 /news 로 보여 준다(2026-11-05).
  // "/" 만 바꾼다 — 화면 안 링크는 쿼리만 쓰고("?section=economy"), /_next·/api·정적 파일은 그대로 둔다.
  // suvisdev.cloud/news 도 같은 페이지라 도메인 연결 전에도 열린다.
  // 보안 머리글(2026-11-28, 충식님 보안 체크리스트 09): 다른 사이트가 우리 화면을 액자로 덮어 클릭을 훔치지 못하게 하고,
  // 형식 추측·주소 유출을 막는다. 우리 화면을 iframe으로 넣는 곳은 없다(유튜브 예고편은 우리가 넣는 쪽이라 무관).
  // CSP는 Next 인라인 스크립트·외부 이미지 정리가 먼저라 아직 걸지 않는다.
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ]
  },
  async rewrites() {
    return {
      beforeFiles: [
        {
          source: "/",
          has: [{ type: "host", value: "news.suvisdev.cloud" }],
          destination: "/news",
        },
      ],
    }
  },
}

export default nextConfig
