import { safeApiErrorMessage } from "@/lib/user-facing-error"

export type ChatbotRoute = {
  chatbot: string
  step: string
  target: string
}

export type ServingServer = {
  node: string
  machine: string
  chatbots: ChatbotRoute[]
}

/** 이 요청을 받은 backend 파드의 노드(노트북/집컴)와, 챗봇별로 지금 답하는 LLM 위치. */
export async function getServingServer(): Promise<ServingServer> {
  const res = await fetch("/api/backend/viewer/admin/server")
  const data = (await res.json()) as ServingServer & { detail?: unknown }
  if (!res.ok) {
    throw new Error(
      safeApiErrorMessage(data.detail, "서버 정보를 불러오지 못했습니다.", res.status)
    )
  }
  return data
}

// ── 운영 제어(2026-10-28) — /viewer/admin/ops → 노트북 ops-agent ─────────────────
export type OpsJob = {
  action: string | null
  target: string
  state: "idle" | "running" | "ok" | "failed"
  error: string | null
  started_at: string | null
  finished_at: string | null
}

export type OpsStatus = {
  reachable: boolean
  detail?: string
  /** 노트북 서버 전체 켜짐·꺼짐. 에이전트를 아직 갱신하지 않았으면 없다 */
  server?: { state: "on" | "off" }
  arda?: {
    available: boolean
    error?: string
    services?: { service: string; state: string; status: string }[]
    ai_mode?: "gpu" | "cpu"
    ai_device?: string | null
  }
  gpu?: {
    name: string
    memory_used_mib: number
    memory_total_mib: number
    utilization_pct: number
  }[]
  ollama?: {
    available: boolean
    error?: string
    loaded?: { name: string; size_vram: number | null; expires_at: string | null }[]
    installed?: string[]
  }
  job?: OpsJob
  /** 노트북 user 타이머의 마지막 실행(12-17). 에이전트를 아직 갱신하지 않았으면 없다 */
  timers?: TimerStatus[]
}

export type TimerStatus = {
  unit: string
  /** 사람이 읽는 이름 — 에이전트(ops_agent.TIMER_UNITS) 한 곳에서 온다 */
  label?: string
  loaded: boolean
  running?: boolean
  result?: string | null
  exit_status?: number | null
  /** 유닉스 초. 부팅 뒤 아직 안 돌았으면 null */
  finished_at?: number | null
  error?: string
}

export type DigestStatus = {
  enabled: boolean
  /** 메일이 다루는 날(어제 소식) */
  day: string | null
  state: "sent" | "sending" | null
  failures: number
  gave_up: boolean
}

export type ErrorsStatus = {
  /** Sentry 읽기 토큰이 없으면 false — 홈 카드에서 줄을 뺀다 */
  enabled: boolean
  /** 최근 24시간 service 태그별 오류 수(0건 서비스는 없음) */
  services: { service: string; count: number }[]
  url: string | null
}

/** 앱별 오류 수 — 백엔드가 Sentry에서 읽는다(토큰은 서버에만). */
export async function getErrorsStatus(): Promise<ErrorsStatus> {
  const res = await fetch("/api/backend/viewer/admin/errors", { cache: "no-store" })
  const data = (await res.json().catch(() => ({}))) as ErrorsStatus & { detail?: unknown }
  if (!res.ok) {
    throw new Error(safeApiErrorMessage(data.detail, "오류 수를 불러오지 못했습니다.", res.status))
  }
  return data
}

/** 오늘 아침 메일 기록 — news 앱(Redis 장부)에서 읽기만 한다. */
export async function getDigestStatus(): Promise<DigestStatus> {
  const res = await fetch("/api/backend/api/v1/news/admin/digest/status", { cache: "no-store" })
  const data = (await res.json().catch(() => ({}))) as DigestStatus & { detail?: unknown }
  if (!res.ok) {
    throw new Error(
      safeApiErrorMessage(data.detail, "아침 메일 상태를 불러오지 못했습니다.", res.status)
    )
  }
  return data
}

export async function getOps(): Promise<OpsStatus> {
  const res = await fetch("/api/backend/viewer/admin/ops", { cache: "no-store" })
  // 서버 전환 중에는 JSON 이 아닌 오류 화면(530 등)이 잠깐 올 수 있다
  const data = (await res.json().catch(() => ({}))) as OpsStatus & { detail?: unknown }
  if (!res.ok) {
    throw new Error(
      safeApiErrorMessage(data.detail, "운영 상태를 불러오지 못했습니다.", res.status)
    )
  }
  return data
}

/** 동작은 접수만 하고 바로 돌아온다 — 진행·결과는 getOps() 의 job 으로 본다. */
export async function postOps(path: string, body?: Record<string, string>): Promise<void> {
  const res = await fetch(`/api/backend/viewer/admin/ops${path}`, {
    method: "POST",
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) {
    const data = (await res.json().catch(() => ({}))) as { detail?: unknown }
    throw new Error(safeApiErrorMessage(data.detail, "요청을 처리하지 못했습니다.", res.status))
  }
}

export type MaintenanceState = { mova: boolean }

/** 점검 모드 — 노트북 에이전트와 무관하게 백엔드 DB 에 있다(노트북이 꺼져도 켜고 끌 수 있다). */
export async function getMaintenanceState(): Promise<MaintenanceState> {
  const res = await fetch("/api/backend/viewer/maintenance", { cache: "no-store" })
  const data = (await res.json()) as MaintenanceState & { detail?: unknown }
  if (!res.ok) {
    throw new Error(
      safeApiErrorMessage(data.detail, "점검 상태를 불러오지 못했습니다.", res.status)
    )
  }
  return data
}

export async function setMaintenance(
  service: keyof MaintenanceState,
  on: boolean
): Promise<MaintenanceState> {
  const res = await fetch(`/api/backend/viewer/admin/ops/maintenance/${service}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ on }),
  })
  const data = (await res.json().catch(() => ({}))) as MaintenanceState & { detail?: unknown }
  if (!res.ok) {
    throw new Error(safeApiErrorMessage(data.detail, "점검 상태를 바꾸지 못했습니다.", res.status))
  }
  return data
}
