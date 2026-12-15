import { safeApiErrorMessage } from "@/lib/user-facing-error"

/** count = 사람, bots = 봇(User-Agent 판정), one_shot = 사람 중 60초 안에 떠난 접속(2026-09-29). */
type DailyVisitorCount = { date: string; count: number; bots: number; one_shot: number }

export type VisitorSummary = {
  now_active: number
  today: number
  today_bots: number
  today_one_shot: number
  last_7_days_total: number
  cumulative_total: number
  last_7_days_series: DailyVisitorCount[]
}

type ApiErrorBody = { detail?: string | unknown }

/** 익명 방문자 heartbeat — 무인증 공개 엔드포인트, 실패해도 사용자에게 노출하지 않는다.
 * 공용 프록시를 거치므로 만료된 access를 refresh로 갱신하는 것도 이 요청이다 — 로그인했으면 계정의 '접속 중'도 갱신. */
export async function pingVisitor(visitorId: string): Promise<void> {
  try {
    await fetch(`/api/backend/api/v1/analytics/visitors/ping`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ visitor_id: visitorId }),
    })
  } catch {
    // 방문 집계 실패는 방문자 경험에 영향을 주면 안 된다 — 조용히 무시.
  }
}

// at: 행동한 시각(ms) — 클릭과 이동한 페이지의 조회가 따로 가 도착 순서가 뒤집혀도 기록 순서가 맞게
export type VisitorEvent = {
  action: "page_view" | "click"
  path: string
  label?: string
  at?: number
}

/** 본 페이지·누른 것 전송 — 로그인했으면 BFF가 살아 있는 토큰을 붙여 계정으로 남는다
 * (app/api/analytics/visitors/events/route.ts). 실패는 조용히 무시. keepalive: 링크를 눌러 다른 사이트로 가도
 * 그 클릭이 간다. */
export async function sendVisitorEvents(visitorId: string, events: VisitorEvent[]): Promise<void> {
  try {
    await fetch(`/api/analytics/visitors/events`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ visitor_id: visitorId, events }),
      keepalive: true,
    })
  } catch {
    // 방문 기록 실패는 방문자 경험에 영향을 주면 안 된다.
  }
}

export type VisitorEventRow = {
  occurred_at: string
  visitor_id: string
  user_id: number | null
  account: string | null
  action: "page_view" | "click"
  path: string
  label: string | null
  // 요청 IP의 지문(원 IP 아님) — 같은 출처끼리 묶어 보고 빼고 볼 때 쓴다. IP를 못 읽은 기록은 null.
  source: string | null
}

export type AccountPresence = {
  user_id: number
  username: string
  nickname: string
  last_seen_at: string | null
  online: boolean
}

async function adminGet<T>(path: string, fallback: string): Promise<T> {
  const res = await fetch(`/api/backend/api/v1/analytics/visitors/${path}`)
  const data = (await res.json()) as T & ApiErrorBody
  if (!res.ok) {
    throw new Error(safeApiErrorMessage((data as ApiErrorBody).detail, fallback, res.status))
  }
  return data
}

export function getVisitorEvents(
  filter: {
    userId?: number
    visitorId?: string
    membersOnly?: boolean
    source?: string
    excludeSource?: string
  } = {}
) {
  const q = new URLSearchParams({ limit: "200" })
  if (filter.userId !== undefined) q.set("user_id", String(filter.userId))
  if (filter.visitorId) q.set("visitor_id", filter.visitorId)
  if (filter.membersOnly) q.set("members_only", "true")
  if (filter.source) q.set("source", filter.source)
  if (filter.excludeSource) q.set("exclude_source", filter.excludeSource)
  return adminGet<VisitorEventRow[]>(`events?${q}`, "방문 기록을 가져오지 못했습니다.")
}

export function getVisitorAccounts() {
  return adminGet<AccountPresence[]>("accounts", "계정 접속 현황을 가져오지 못했습니다.")
}

export async function getVisitorSummary(): Promise<VisitorSummary> {
  const res = await fetch("/api/backend/api/v1/analytics/visitors/summary")
  const data = (await res.json()) as VisitorSummary & ApiErrorBody
  if (!res.ok) {
    throw new Error(
      safeApiErrorMessage(data.detail, "방문자 통계를 가져오지 못했습니다.", res.status)
    )
  }
  return data
}
