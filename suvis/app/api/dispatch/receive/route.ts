import { NextResponse } from "next/server"
import { backendFetch, BACKEND_DOWN } from "@/lib/backend-client"
import { cookieBearer } from "@/lib/auth-bff"

export async function GET(request: Request) {
  try {
    const { searchParams } = new URL(request.url)
    const limit = searchParams.get("limit") ?? "50"
    const auth = await cookieBearer()
    const res = await backendFetch(`/api/v1/dispatch/receive?limit=${limit}`, {
      headers: auth ? { Authorization: auth } : {},
    })
    const data: unknown = await res.json()
    return NextResponse.json(data, { status: res.status })
  } catch {
    return NextResponse.json({ detail: BACKEND_DOWN }, { status: 502 })
  }
}

// 외부 시스템 수신(POST)은 여기서 받지 않는다 — 백엔드 `/api/v1/dispatch/receive`로 바로 보낸다(2026-11-28).
// 이 프록시를 거치면 모두 Vercel IP 하나로 세져, 잘못된 요청 반복만으로 정상 발신까지 요청 제한에 걸린다.

export async function DELETE(request: Request) {
  try {
    const { searchParams } = new URL(request.url)
    const id = searchParams.get("id")
    const auth = await cookieBearer()
    const res = await backendFetch(`/api/v1/dispatch/receive/${id}`, {
      method: "DELETE",
      headers: auth ? { Authorization: auth } : {},
    })
    return new NextResponse(null, { status: res.status })
  } catch {
    return NextResponse.json({ detail: BACKEND_DOWN }, { status: 502 })
  }
}
