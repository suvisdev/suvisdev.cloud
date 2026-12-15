import { NextResponse } from "next/server"
import { backendFetch, BACKEND_DOWN, clientIpHeaders } from "@/lib/backend-client"
import { cookieBearer } from "@/lib/auth-bff"

export async function POST(request: Request) {
  const auth = await cookieBearer()
  try {
    const body = await request.json()
    const res = await backendFetch("/mova/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...clientIpHeaders(request),
        ...(auth ? { Authorization: auth } : {}),
      },
      body: JSON.stringify(body),
    })
    let data: unknown
    try {
      data = await res.json()
    } catch {
      data = { detail: `Backend response error (${res.status})` }
    }
    return NextResponse.json(data, { status: res.status })
  } catch {
    return NextResponse.json({ detail: BACKEND_DOWN }, { status: 502 })
  }
}
