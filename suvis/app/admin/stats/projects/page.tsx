"use client"

import { useEffect, useMemo, useState } from "react"
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"
import { Loader2 } from "lucide-react"
import {
  flattenMetrics,
  getProjectReport,
  listReportProjects,
  type ProjectReport,
} from "@/lib/project-reports-api"

// 홈 AI·mova는 이 저장소 안이라 방문자 추적(별도 작업)이 붙으면 여기에 같이 나온다. 쿠모니지·arda는 각 저장소가 숫자만 보낸다.
const KNOWN_PROJECTS = [
  { id: "home", label: "홈 AI" },
  { id: "mova", label: "mova" },
  { id: "arda", label: "arda" },
  { id: "kumoniji", label: "kumoniji" },
]

const tooltipStyle = {
  background: "#fff",
  border: "1px solid #e2e8f0",
  borderRadius: 8,
  fontSize: 12,
}
const axisTick = { fontSize: 10, fill: "#94a3b8" }

function formatTime(iso: string): string {
  return new Date(iso).toLocaleString("ko-KR", { dateStyle: "short", timeStyle: "short" })
}

export default function AdminStatsProjectsPage() {
  const [projects, setProjects] = useState(KNOWN_PROJECTS)
  const [project, setProject] = useState("kumoniji")
  const [data, setData] = useState<ProjectReport | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [metricKey, setMetricKey] = useState<string>("")

  useEffect(() => {
    listReportProjects()
      .then((ids) => {
        const extra = ids.filter((id) => !KNOWN_PROJECTS.some((p) => p.id === id))
        setProjects([...KNOWN_PROJECTS, ...extra.map((id) => ({ id, label: id }))])
      })
      .catch((e: Error) => setError(e.message))
  }, [])

  useEffect(() => {
    setData(null)
    setError(null)
    getProjectReport(project)
      .then(setData)
      .catch((e: Error) => setError(e.message))
  }, [project])

  const { rows, keys } = useMemo(() => {
    const byDay = new Map((data?.daily ?? []).map((d) => [d.day, flattenMetrics(d.metrics)]))
    const keys = Array.from(new Set([...byDay.values()].flatMap((m) => Object.keys(m)))).sort()
    const days = [...byDay.keys()].sort()
    const rows: Record<string, string | number>[] = []
    if (days.length === 0) return { rows, keys }
    // 활동이 없는 날은 보내는 쪽이 행을 안 만든다(쿠모니지) — 첫날~마지막 날 사이 빈 날은 0으로 채운다
    const zero = Object.fromEntries(keys.map((k) => [k, 0]))
    const end = new Date(`${days[days.length - 1]}T00:00:00Z`)
    for (let d = new Date(`${days[0]}T00:00:00Z`); d <= end; d.setUTCDate(d.getUTCDate() + 1)) {
      const day = d.toISOString().slice(0, 10)
      rows.push({ day: day.slice(5), ...zero, ...byDay.get(day) })
    }
    return { rows, keys }
  }, [data])
  const shownKey = keys.includes(metricKey) ? metricKey : (keys[0] ?? "")

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {projects.map((p) => (
          <button
            key={p.id}
            type="button"
            onClick={() => setProject(p.id)}
            className={`rounded-full border px-4 py-1.5 text-sm font-medium ${
              project === p.id
                ? "border-emerald-600 bg-emerald-600 text-white"
                : "border-slate-200 bg-white text-slate-600 hover:border-slate-400"
            }`}
          >
            {p.label}
          </button>
        ))}
      </div>

      {error && (
        <p className="rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-600">
          {error}
        </p>
      )}

      {!data && !error && (
        <div className="flex items-center justify-center py-20 text-sm text-slate-400">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          불러오는 중...
        </div>
      )}

      {data && (
        <>
          <section className="rounded-2xl border border-slate-200 bg-white p-5">
            <h2 className="text-sm font-semibold text-slate-700">보안 점검</h2>
            {!data.last_report ? (
              <p className="mt-2 text-sm text-slate-400">받은 점검 결과가 없습니다.</p>
            ) : (
              <div className="mt-2 space-y-1 text-sm">
                <p>
                  마지막 실행 {formatTime(data.last_report.ran_at)} ·{" "}
                  <span
                    className={
                      data.last_report.ok ? "text-emerald-700" : "font-semibold text-red-600"
                    }
                  >
                    {data.last_report.ok
                      ? "이상 없음"
                      : `문제 ${data.last_report.problems.length}건`}
                  </span>
                </p>
                {data.stale && (
                  <p className="font-semibold text-amber-600">
                    점검이 안 돌고 있음 — 하루 반 넘게 결과가 없습니다.
                  </p>
                )}
                {!data.last_report.ok && (
                  <ul className="list-disc pl-5 text-red-600">
                    {data.last_report.problems.map((p, i) => (
                      <li key={i}>{p}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
            {data.recent_reports.length > 1 && (
              <ul className="mt-3 max-h-48 overflow-y-auto text-xs text-slate-500">
                {data.recent_reports.map((r) => (
                  <li key={r.ran_at}>
                    {formatTime(r.ran_at)} — {r.ok ? "이상 없음" : `문제 ${r.problems.length}건`}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="rounded-2xl border border-slate-200 bg-white p-5">
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-slate-700">일별 지표 (최근 90일)</h2>
              {keys.length > 0 && (
                <select
                  value={shownKey}
                  onChange={(e) => setMetricKey(e.target.value)}
                  className="rounded border border-slate-200 px-2 py-1 text-xs"
                >
                  {keys.map((k) => (
                    <option key={k} value={k}>
                      {k}
                    </option>
                  ))}
                </select>
              )}
            </div>
            {rows.length === 0 ? (
              <p className="mt-2 text-sm text-slate-400">
                {project === "home" || project === "mova"
                  ? "이 프로젝트의 방문자 지표는 방문자 추적 작업이 머지되면 여기에 붙습니다. 지금은 사이트 전체 방문자만 '방문자' 탭에 있습니다."
                  : "받은 지표가 없습니다."}
              </p>
            ) : (
              <div className="mt-3 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={rows}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                    <XAxis dataKey="day" tick={axisTick} />
                    <YAxis tick={axisTick} allowDecimals={false} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Line
                      type="monotone"
                      dataKey={shownKey}
                      stroke="#059669"
                      strokeWidth={2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  )
}
