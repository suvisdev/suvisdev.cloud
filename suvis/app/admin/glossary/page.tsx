"use client"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { Loader2 } from "lucide-react"
import { AdminMenuButton } from "../_components/admin-menu-button"
import { getSuvisSession } from "@/lib/suvis-session"
import {
  approveGlossaryCandidate,
  listGlossaryCandidates,
  rejectGlossaryCandidate,
  type GlossaryCandidate,
  type GlossaryStatus,
} from "@/lib/glossary-api"

const TABS: { status: GlossaryStatus; label: string }[] = [
  { status: "pending", label: "승인 대기" },
  { status: "approved", label: "사전에 있음" },
  { status: "rejected", label: "넣지 않음" },
  { status: "no_source", label: "근거 없음" },
]

// 자유 이용 허락(CC BY-SA) 자료의 뜻풀이만 그대로 채워 둔다. 그 밖의 자료는 읽고 직접 쓴다
const FREE_SOURCES = ["우리말샘", "wiktionary", "wikipedia"]

function initialMeaning(candidate: GlossaryCandidate): string {
  if (candidate.meaning) return candidate.meaning
  const free = candidate.sources.find((s) => FREE_SOURCES.some((name) => s.source.includes(name)))
  return free ? free.meaning.slice(0, 200) : ""
}

export default function AdminGlossaryPage() {
  const router = useRouter()
  const [status, setStatus] = useState<GlossaryStatus>("pending")
  const [candidates, setCandidates] = useState<GlossaryCandidate[] | null>(null)
  const [meanings, setMeanings] = useState<Record<number, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<number | null>(null)

  useEffect(() => {
    const session = getSuvisSession()
    if (!session || session.role !== "admin") {
      router.replace("/")
      return
    }
    // 탭을 빨리 바꾸면 앞 탭의 늦은 응답이 지금 탭 목록을 덮는다 — 지난 요청의 응답은 버린다
    let current = true
    listGlossaryCandidates(status)
      .then((rows) => {
        if (!current) return
        setCandidates(rows)
        setMeanings(Object.fromEntries(rows.map((c) => [c.id, initialMeaning(c)])))
      })
      .catch((e: Error) => {
        if (!current) return
        setCandidates([])
        setError(e.message)
      })
    return () => {
      current = false
    }
  }, [router, status])

  const decide = async (id: number, action: () => Promise<GlossaryCandidate>) => {
    setBusyId(id)
    setError(null)
    try {
      const updated = await action()
      // 같은 탭에 남는 변경(승인한 말의 뜻 고치기)은 그 줄만 바꾸고, 다른 상태가 된 줄은 목록에서 뺀다
      setCandidates(
        (prev) =>
          prev?.flatMap((c) => {
            if (c.id !== id) return [c]
            return updated.status === status ? [updated] : []
          }) ?? null
      )
    } catch (err) {
      setError(err instanceof Error ? err.message : "처리하지 못했습니다.")
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="min-h-screen">
      <header className="flex h-16 items-center border-b border-slate-200 bg-white px-4 md:px-6 lg:px-8">
        <div className="flex items-center gap-2">
          <AdminMenuButton />
          <div>
            <h1 className="text-base font-bold text-slate-800 md:text-lg">용어 사전</h1>
            <p className="text-xs text-slate-400">
              채팅에서 나온 모르는 말 — 승인한 말만 mova 검색어 풀이에 쓰입니다(반영까지 최대 10분)
            </p>
          </div>
        </div>
      </header>

      <div className="p-4 md:p-6 lg:p-8">
        <div className="mb-4 flex gap-2">
          {TABS.map((tab) => (
            <button
              key={tab.status}
              type="button"
              onClick={() => {
                setCandidates(null)
                setError(null)
                setStatus(tab.status)
              }}
              className={`h-8 rounded-full border px-3 text-xs font-medium transition-colors ${
                status === tab.status
                  ? "border-slate-800 bg-slate-800 text-white"
                  : "border-slate-300 text-slate-700 hover:bg-slate-50"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {error && (
          <p className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-600">
            {error}
          </p>
        )}

        {!candidates && (
          <div className="flex items-center justify-center py-20 text-sm text-slate-400">
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            불러오는 중...
          </div>
        )}
        {candidates?.length === 0 && !error && (
          <p className="py-20 text-center text-sm text-slate-400">해당하는 낱말이 없습니다.</p>
        )}

        <div className="grid gap-3 lg:grid-cols-2">
          {candidates?.map((c) => (
            <div
              key={c.id}
              className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4"
            >
              <div>
                <span className="font-semibold text-slate-800">{c.term}</span>
                {c.example && <p className="mt-1 text-sm text-slate-500">발화: {c.example}</p>}
              </div>

              {c.sources.length === 0 ? (
                <p className="text-sm text-slate-400">
                  공개 자료에서 뜻풀이를 찾지 못했습니다 — 승인할 수 없습니다.
                </p>
              ) : (
                <ul className="flex flex-col gap-2">
                  {c.sources.map((s) => (
                    <li
                      key={`${s.source}-${s.meaning}`}
                      className="rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-700"
                    >
                      <span className="mr-1 text-xs font-medium text-slate-400">
                        {s.url ? (
                          <a href={s.url} target="_blank" rel="noreferrer" className="underline">
                            {s.source}
                          </a>
                        ) : (
                          s.source
                        )}
                      </span>
                      {s.meaning}
                    </li>
                  ))}
                </ul>
              )}

              {c.sources.length > 0 && (
                <textarea
                  value={meanings[c.id] ?? ""}
                  onChange={(e) => setMeanings((prev) => ({ ...prev, [c.id]: e.target.value }))}
                  maxLength={200}
                  rows={2}
                  placeholder="사전에 넣을 뜻 (자료를 읽고 짧게 직접 씁니다)"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-800"
                />
              )}

              <div className="flex gap-2">
                {c.sources.length > 0 && (
                  <button
                    type="button"
                    disabled={busyId === c.id || !(meanings[c.id] ?? "").trim()}
                    onClick={() =>
                      void decide(c.id, () => approveGlossaryCandidate(c.id, meanings[c.id]))
                    }
                    className="h-8 rounded-full bg-slate-800 px-4 text-xs font-medium text-white disabled:opacity-50"
                  >
                    {c.status === "approved" ? "뜻 고치기" : "승인"}
                  </button>
                )}
                {c.status !== "rejected" && (
                  <button
                    type="button"
                    disabled={busyId === c.id}
                    onClick={() => void decide(c.id, () => rejectGlossaryCandidate(c.id))}
                    className="h-8 rounded-full border border-slate-300 px-4 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                  >
                    {c.status === "approved" ? "사전에서 내리기" : "넣지 않음"}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
