import { NextResponse } from "next/server"
import { cookies } from "next/headers"
import { backendFetch, clientIpHeaders } from "@/lib/backend-client"
import { ACCESS_COOKIE, gatewayPost, isExpired, REFRESH_COOKIE } from "@/lib/auth-bff"

// 방문 기록 전용 프록시 — 공용 프록시(forwardToBackend)와 proxy.ts matcher를 일부러 쓰지 않는다.
// 둘은 access가 만료되면 refresh로 쿠키를 다시 써 준다. 로그아웃 버튼 클릭 기록이 로그아웃과 동시에 나가
// 갱신에 성공하면, 늦게 도착한 이 응답이 로그아웃이 지운 쿠키를 되살린다(2026-12-08 Codex 17차).
// 그래서 쿠키를 쓰지 않는다. access가 살아 있으면 그대로 넘기고, 만료됐으면 auth 게이트웨이에 refresh를 **회전 없이**
// 확인해(`/auth/session/subject` — 로그아웃한 세션은 거절) 그 순간의 계정을 공유 비밀값과 함께 넘긴다. 행동한 즉시
// 그때의 쿠키로 정하므로 갱신을 기다리거나 다시 보낼 일이 없다(그 방식은 18~27차마다 새 틈이 생겨 버렸다).
export async function POST(request: Request) {
  // 우리 화면에서 보낸 JSON만 받는다 — 같은 사이트의 다른 서브도메인 페이지도 SameSite=Lax 쿠키를 실어
  // 보낼 수 있어, 확인하지 않으면 남의 계정에 가짜 기록·"접속 중"을 만들 수 있다. fetch POST는 Origin을 붙인다.
  if (request.headers.get("origin") !== new URL(request.url).origin) {
    return new NextResponse(null, { status: 403 })
  }
  if (!request.headers.get("content-type")?.startsWith("application/json")) {
    return new NextResponse(null, { status: 415 })
  }
  const jar = await cookies()
  const access = jar.get(ACCESS_COOKIE)?.value
  const refresh = jar.get(REFRESH_COOKIE)?.value
  const headers: Record<string, string> = {
    "content-type": "application/json",
    ...clientIpHeaders(request),
  }
  // 실제 만료만 본다 — 여기서는 갱신하지 않으니 30초 여유를 두면 refresh 없는 OAuth 회원의 마지막 30초가 익명이 된다(23차).
  if (access && !isExpired(access, 0)) headers.authorization = `Bearer ${access}`
  else if (refresh) Object.assign(headers, await sessionAccount(refresh))
  const ua = request.headers.get("user-agent")
  if (ua) headers["user-agent"] = ua // 봇 판정용
  try {
    const res = await backendFetch("/api/v1/analytics/visitors/events", {
      method: "POST",
      headers,
      body: await request.text(),
    })
    return new NextResponse(null, { status: res.status })
  } catch {
    return new NextResponse(null, { status: 502 })
  }
}

// access가 만료된 회원의 계정 — refresh를 회전 없이 확인한다. 백엔드는 공유 비밀값이 맞을 때만 X-Visitor-User를
// 믿으므로 비밀값이 없으면 보내지 않는다. 인증 서버 장애·로그아웃한 세션이면 익명으로 남긴다.
async function sessionAccount(refresh: string): Promise<Record<string, string>> {
  const secret = process.env.BFF_SHARED_SECRET
  if (!secret) return {}
  try {
    const r = await gatewayPost(
      "/auth/session/subject",
      { refresh_token: refresh },
      AbortSignal.timeout(3_000)
    )
    if (!r.ok) return {}
    const { sub } = (await r.json()) as { sub?: unknown }
    return typeof sub === "string" ? { "x-visitor-user": sub, "x-bff-secret": secret } : {}
  } catch {
    return {}
  }
}
