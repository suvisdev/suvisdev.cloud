const BACKEND_URL =
  process.env.BACKEND_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000"

export const BACKEND_DOWN =
  "Backend unreachable. Start API in suvisdev: uvicorn main:app --reload"

export function backendFetch(path: string, init?: RequestInit): Promise<Response> {
  return fetch(`${BACKEND_URL}${path}`, init)
}

/** 요청 제한용 원 IP 전달 — 백엔드는 공유 비밀값이 맞을 때만 X-Client-IP를 믿는다(shared/security/rate_limit.py).
 * Vercel은 X-Forwarded-For를 직접 연결한 클라이언트 IP로 덮어써서 첫 요소를 위조할 수 없다. 비밀값이 없으면(로컬) 빈 값. */
export function clientIpHeaders(request: Request): Record<string, string> {
  const secret = process.env.BFF_SHARED_SECRET
  const ip = request.headers.get("x-forwarded-for")?.split(",")[0]?.trim()
  return secret && ip ? { "x-bff-secret": secret, "x-client-ip": ip } : {}
}
