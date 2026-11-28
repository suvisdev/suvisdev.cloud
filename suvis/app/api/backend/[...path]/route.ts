import { forwardToBackend } from "@/lib/auth-bff"

// catch-all BFF 프록시 — 브라우저의 모든 백엔드 호출을 여기서 대행한다.
// httpOnly 쿠키를 Bearer로 붙여 백엔드에 전달하고 401이면 리프레시(공용 forwardToBackend가 처리).
// 클라이언트는 토큰을 갖지 않는다 — 인증은 쿠키가 진다.
const API_BASE =
  process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"

type Ctx = { params: Promise<{ path: string[] }> }

// 외부 시스템 수신은 백엔드로 바로 보낸다 — 이 프록시를 거치면 모두 Vercel IP 하나로 세져 남이 요청 한도를 다 쓴다.
// 실제로 보낼 URL을 백엔드처럼 해석해(./.. 정리, %xx 풀기, 겹친 / 하나로) 비교한다 — 못 풀면 막는다.
function isReceivePath(url: string): boolean {
  try {
    const path = decodeURIComponent(new URL(url).pathname)
      .replace(/\/{2,}/g, "/")
      .replace(/\/+$/, "")
    return path.endsWith("/api/v1/dispatch/receive")
  } catch {
    return true
  }
}

async function proxy(request: Request, ctx: Ctx, method: string) {
  const { path } = await ctx.params
  const url = `${API_BASE}/${path.join("/")}${new URL(request.url).search}`
  if (method === "POST" && isReceivePath(url)) {
    return Response.json({ detail: "수신은 백엔드 주소로 직접 보내 주세요." }, { status: 404 })
  }
  return forwardToBackend(request, url, method)
}

export const GET = (req: Request, ctx: Ctx) => proxy(req, ctx, "GET")
export const POST = (req: Request, ctx: Ctx) => proxy(req, ctx, "POST")
export const PUT = (req: Request, ctx: Ctx) => proxy(req, ctx, "PUT")
export const PATCH = (req: Request, ctx: Ctx) => proxy(req, ctx, "PATCH")
export const DELETE = (req: Request, ctx: Ctx) => proxy(req, ctx, "DELETE")
