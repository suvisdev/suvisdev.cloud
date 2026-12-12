import { safeApiErrorMessage } from "@/lib/user-facing-error"

/** 다른 프로젝트(쿠모니지·arda 등)가 보낸 보안 점검 결과·일별 지표 — 어드민만 본다(2026-12-12). */
export type SecurityReport = { ran_at: string; ok: boolean; problems: string[] }
export type DailyMetrics = { day: string; metrics: Record<string, unknown> }
export type ProjectReport = {
  project: string
  last_report: SecurityReport | null
  stale: boolean
  recent_reports: SecurityReport[]
  daily: DailyMetrics[]
}

type ApiErrorBody = { detail?: string | unknown }

const BASE = "/api/backend/api/v1/reports"

async function getJson<T>(url: string, fallback: string): Promise<T> {
  const res = await fetch(url)
  let data: T & ApiErrorBody
  try {
    data = (await res.json()) as T & ApiErrorBody
  } catch {
    throw new Error(`${fallback} (${res.status})`)
  }
  if (!res.ok) throw new Error(safeApiErrorMessage(data.detail, fallback, res.status))
  return data
}

export function listReportProjects(): Promise<string[]> {
  return getJson<string[]>(`${BASE}/projects`, "프로젝트 목록을 가져오지 못했습니다.")
}

export function getProjectReport(project: string, days = 90): Promise<ProjectReport> {
  return getJson<ProjectReport>(
    `${BASE}/projects/${encodeURIComponent(project)}?days=${days}`,
    "프로젝트 보고를 가져오지 못했습니다."
  )
}

/** {"active": 8, "games": {"multi": 1}} → {"active": 8, "games.multi": 1} — 숫자만 남긴다. */
export function flattenMetrics(obj: Record<string, unknown>, prefix = ""): Record<string, number> {
  const out: Record<string, number> = {}
  for (const [k, v] of Object.entries(obj)) {
    const key = prefix ? `${prefix}.${k}` : k
    if (typeof v === "number") out[key] = v
    else if (v && typeof v === "object" && !Array.isArray(v))
      Object.assign(out, flattenMetrics(v as Record<string, unknown>, key))
  }
  return out
}
