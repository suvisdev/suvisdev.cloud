"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { Loader2 } from "lucide-react"
import {
  getDigestStatus,
  getErrorsStatus,
  getOps,
  type DigestStatus,
  type ErrorsStatus,
  type TimerStatus,
} from "@/lib/admin-dashboard-api"
import { listGlossaryCandidates } from "@/lib/glossary-api"
import { getProjectReport, listReportProjects, type ProjectReport } from "@/lib/project-reports-api"

// 홈의 첫 질문 "지금 문제 있나?"에만 답한다(2026-12-17, NN/g·Google SRE·Prometheus 지침).
// 밤 작업은 마지막 실행 결과와 시각으로 본다 — 하루 한 번 도는 작업이 26시간 넘게 안 돌았으면 확인 대상.

type Level = "ok" | "warn" | "bad" | "info"
type Row = { key: string; label: string; level: Level; text: string; href?: string }

const DAILY_LIMIT_S = 26 * 3600

function ago(seconds: number): string {
  if (seconds < 3600) return `${Math.max(1, Math.round(seconds / 60))}분 전`
  if (seconds < 86400) return `${Math.round(seconds / 3600)}시간 전`
  return `${Math.round(seconds / 86400)}일 전`
}

function timerRow(t: TimerStatus, nowS: number): Row {
  const base = { key: t.unit, label: t.label ?? t.unit }
  if (t.error) return { ...base, level: "warn", text: "상태 확인 실패" }
  if (t.running) return { ...base, level: "info", text: "실행 중" }
  // 노트북을 켠 직후에는 기록이 비어 있다 — 정해진 시각에 돌 테니 경고가 아니다
  if (t.finished_at == null) return { ...base, level: "info", text: "켜진 뒤 아직 안 돎" }
  const age = nowS - t.finished_at
  if (t.result !== "success" || (t.exit_status ?? 0) !== 0) {
    return { ...base, level: "bad", text: `실패(${ago(age)}) — 노트북 로그 확인` }
  }
  if (age > DAILY_LIMIT_S) {
    return { ...base, level: "warn", text: `${ago(age)} 마지막 성공 — 26시간 넘게 안 돎` }
  }
  return { ...base, level: "ok", text: `${ago(age)} 성공` }
}

function digestRow(d: DigestStatus): Row {
  const base = { key: "digest", label: "아침 메일" }
  if (!d.enabled) return { ...base, level: "info", text: "메일 설정 없음(꺼짐)" }
  if (d.state === "sent") return { ...base, level: "ok", text: `보냄(${d.day} 소식)` }
  if (d.gave_up) return { ...base, level: "bad", text: `발송 ${d.failures}번 실패 — 오늘은 멈춤` }
  if (d.state === "sending") return { ...base, level: "warn", text: "보내는 중으로 멈춰 있음" }
  if (d.failures > 0)
    return { ...base, level: "warn", text: `발송 ${d.failures}번 실패, 다시 시도 중` }
  return { ...base, level: "info", text: "아직 안 보냄" }
}

// 다른 저장소(쿠모니지 등)가 보낸 보안 점검 결과 — 타이머 "성공"은 점검이 돌았다는 뜻일 뿐이다
function securityRow(r: ProjectReport): Row | null {
  if (!r.last_report) return null
  const base = { key: `security-${r.project}`, label: `${r.project} 보안 점검 결과` }
  const href = "/admin/stats/projects"
  if (!r.last_report.ok) {
    return { ...base, level: "bad", text: `문제 ${r.last_report.problems.length}건`, href }
  }
  if (r.stale) return { ...base, level: "warn", text: "하루 반 넘게 결과 없음", href }
  return { ...base, level: "ok", text: "이상 없음" }
}

async function securityRows(): Promise<Row[]> {
  const projects = await listReportProjects()
  const reports = await Promise.all(projects.map((p) => getProjectReport(p, 1)))
  return reports.map(securityRow).filter((r): r is Row => r !== null)
}

function errorsRow(e: ErrorsStatus): Row {
  const base = { key: "errors", label: "미해결 앱 오류(24시간)" }
  if (e.services.length === 0) return { ...base, level: "ok", text: "없음" }
  const text = e.services.map((s) => `${s.service} ${s.count}건`).join(" · ")
  return { ...base, level: "warn", text, href: e.url ?? undefined }
}

const ORDER: Record<Level, number> = { bad: 0, warn: 1, info: 2, ok: 3 }

const DOT: Record<Level, string> = {
  ok: "bg-emerald-500",
  warn: "bg-amber-500",
  bad: "bg-red-500",
  info: "bg-slate-300",
}

export function AttentionCard() {
  const [rows, setRows] = useState<Row[] | null>(null)

  useEffect(() => {
    Promise.allSettled([
      getOps(),
      getDigestStatus(),
      listGlossaryCandidates("pending"),
      securityRows(),
      getErrorsStatus(),
    ]).then(([ops, digest, glossary, security, errors]) => {
      const nowS = Date.now() / 1000
      const next: Row[] = []
      if (ops.status === "fulfilled" && ops.value.reachable) {
        for (const t of ops.value.timers ?? []) if (t.loaded) next.push(timerRow(t, nowS))
      } else {
        next.push({
          key: "ops",
          label: "밤 작업",
          level: "warn",
          text: "운영 에이전트 연결 안 됨",
        })
      }
      next.push(
        digest.status === "fulfilled"
          ? digestRow(digest.value)
          : { key: "digest", label: "아침 메일", level: "warn", text: "상태 확인 실패" }
      )
      if (glossary.status === "fulfilled") {
        const n = glossary.value.length
        next.push({
          key: "glossary",
          label: "용어 사전",
          level: n > 0 ? "warn" : "ok",
          text: n > 0 ? `승인 대기 ${n}건` : "대기 없음",
          href: n > 0 ? "/admin/glossary" : undefined,
        })
      } else {
        next.push({ key: "glossary", label: "용어 사전", level: "warn", text: "목록 확인 실패" })
      }
      if (security.status === "fulfilled") {
        next.push(...security.value)
      } else {
        next.push({ key: "security", label: "보안 점검 결과", level: "warn", text: "확인 실패" })
      }
      if (errors.status === "rejected") {
        next.push({
          key: "errors",
          label: "미해결 앱 오류(24시간)",
          level: "warn",
          text: "Sentry 확인 실패",
        })
      } else if (errors.value.enabled) {
        next.push(errorsRow(errors.value))
      }
      // 문제부터 — 빨강·주황이 맨 위에 오게(같은 등급은 원래 순서)
      setRows(next.sort((a, b) => ORDER[a.level] - ORDER[b.level]))
    })
  }, [])

  const issues = rows?.filter((r) => r.level === "warn" || r.level === "bad").length ?? 0

  return (
    <section className="mb-6 rounded-2xl border border-slate-200 bg-white p-5">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-sm font-bold text-slate-800">확인할 것</h2>
        {rows && (
          <span
            className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
              issues > 0 ? "bg-amber-100 text-amber-800" : "bg-emerald-100 text-emerald-700"
            }`}
          >
            {issues > 0 ? `${issues}건 확인 필요` : "이상 없음"}
          </span>
        )}
      </div>
      {!rows ? (
        <div className="flex items-center py-4 text-sm text-slate-400">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          불러오는 중...
        </div>
      ) : (
        <ul className="divide-y divide-slate-100">
          {rows.map((r) => (
            <li key={r.key} className="flex items-center justify-between gap-3 py-2 text-sm">
              <span className="flex items-center gap-2 text-slate-700">
                <span className={`h-2 w-2 shrink-0 rounded-full ${DOT[r.level]}`} />
                {r.label}
              </span>
              {r.href ? (
                <Link
                  href={r.href}
                  className="text-right text-xs font-medium text-amber-700 underline underline-offset-2"
                >
                  {r.text}
                </Link>
              ) : (
                <span className="text-right text-xs text-slate-500">{r.text}</span>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
