import { safeApiErrorMessage } from "@/lib/user-facing-error"

export type GlossaryStatus = "pending" | "approved" | "rejected" | "no_source"

export type GlossarySource = {
  source: string
  meaning: string
  url: string | null
}

export type GlossaryCandidate = {
  id: number
  term: string
  status: GlossaryStatus
  meaning: string | null
  sources: GlossarySource[]
  example: string | null
  created_at: string
}

type ApiErrorBody = { detail?: string | unknown }

async function glossaryFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api/backend/mova/glossary/candidates${path}`, init)
  const data = (await res.json()) as T & ApiErrorBody
  if (!res.ok) {
    throw new Error(safeApiErrorMessage(data.detail, "요청을 처리하지 못했습니다.", res.status))
  }
  return data
}

export function listGlossaryCandidates(status: GlossaryStatus): Promise<GlossaryCandidate[]> {
  return glossaryFetch<GlossaryCandidate[]>(`?status=${status}`)
}

export function approveGlossaryCandidate(id: number, meaning: string): Promise<GlossaryCandidate> {
  return glossaryFetch<GlossaryCandidate>(`/${id}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ meaning }),
  })
}

export function rejectGlossaryCandidate(id: number): Promise<GlossaryCandidate> {
  return glossaryFetch<GlossaryCandidate>(`/${id}/reject`, { method: "POST" })
}
