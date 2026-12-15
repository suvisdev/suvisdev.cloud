"use client"

import { useEffect, useRef, useState } from "react"
import { Loader2, X } from "lucide-react"
import {
  getVisitorAccounts,
  getVisitorEvents,
  type AccountPresence,
  type VisitorEventRow,
} from "@/lib/visitor-analytics-api"

const REFRESH_MS = 30_000

type Filter = {
  userId?: number
  visitorId?: string
  membersOnly?: boolean
  source?: string
  excludeSource?: string
  name: string
} | null

const timeFormat = new Intl.DateTimeFormat("ko-KR", {
  timeZone: "Asia/Seoul",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  hour12: false,
})

function ago(iso: string): string {
  const minutes = Math.floor((Date.now() - new Date(iso).getTime()) / 60_000)
  if (minutes < 1) return "방금"
  if (minutes < 60) return `${minutes}분 전`
  if (minutes < 60 * 24) return `${Math.floor(minutes / 60)}시간 전`
  return `${Math.floor(minutes / (60 * 24))}일 전`
}

function who(row: VisitorEventRow): string {
  return row.account ?? `익명 ${row.visitor_id.slice(0, 6)}`
}

function AccountsSection({
  accounts,
  onPick,
}: {
  accounts: AccountPresence[]
  onPick: (f: Filter) => void
}) {
  const online = accounts.filter((a) => a.online).length
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5">
      <h2 className="mb-3 text-sm font-bold text-slate-800">
        계정 접속 현황{" "}
        <span className="font-normal text-slate-500">
          · 접속 중 {online}명 / 가입 {accounts.length}명
        </span>
      </h2>
      <div className="max-h-72 overflow-y-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-white text-left text-xs text-slate-500">
            <tr>
              <th className="py-1.5 font-medium">상태</th>
              <th className="py-1.5 font-medium">아이디</th>
              <th className="py-1.5 font-medium">닉네임</th>
              <th className="py-1.5 font-medium">마지막 접속</th>
            </tr>
          </thead>
          <tbody>
            {accounts.map((a) => (
              <tr
                key={a.user_id}
                onClick={() => onPick({ userId: a.user_id, name: a.username })}
                className="cursor-pointer border-t border-slate-100 hover:bg-slate-50"
              >
                <td className="py-1.5">
                  {a.online ? (
                    <span className="inline-flex items-center gap-1 text-emerald-600">
                      <span className="h-2 w-2 rounded-full bg-emerald-500" />
                      접속 중
                    </span>
                  ) : a.last_seen_at ? (
                    <span className="text-slate-500">접속 안 함</span>
                  ) : (
                    <span className="text-slate-400">기록 없음</span>
                  )}
                </td>
                <td className="py-1.5 font-medium text-slate-800">{a.username}</td>
                <td className="py-1.5 text-slate-600">{a.nickname}</td>
                <td className="py-1.5 text-slate-500">
                  {a.last_seen_at ? ago(a.last_seen_at) : "-"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

function EventsSection({
  events,
  filter,
  onPick,
}: {
  events: VisitorEventRow[] | null
  filter: Filter
  onPick: (f: Filter) => void
}) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5">
      <div className="mb-3 flex items-center gap-2">
        <h2 className="text-sm font-bold text-slate-800">최근 방문 기록</h2>
        {!filter && (
          <button
            type="button"
            onClick={() => onPick({ membersOnly: true, name: "회원" })}
            className="rounded-full border border-slate-200 px-2.5 py-0.5 text-xs text-slate-600 hover:bg-slate-50"
          >
            회원만 보기
          </button>
        )}
        {filter && (
          <button
            type="button"
            onClick={() => onPick(null)}
            className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-700 hover:bg-slate-200"
          >
            {filter.excludeSource ? `${filter.name} 빼고 보는 중` : `${filter.name}만 보는 중`}{" "}
            <X className="h-3 w-3" />
          </button>
        )}
      </div>
      {events === null ? (
        <div className="flex items-center py-10 text-sm text-slate-400">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          불러오는 중...
        </div>
      ) : events.length === 0 ? (
        <p className="py-6 text-sm text-slate-400">기록이 없어요.</p>
      ) : (
        <table className="w-full text-sm">
          <thead className="text-left text-xs text-slate-500">
            <tr>
              <th className="py-1.5 font-medium">시각</th>
              <th className="py-1.5 font-medium">누가</th>
              <th className="py-1.5 font-medium">한 일</th>
              <th className="py-1.5 font-medium">페이지</th>
              <th className="py-1.5 font-medium">출처</th>
            </tr>
          </thead>
          <tbody>
            {events.map((e, i) => (
              <tr key={`${e.occurred_at}-${i}`} className="border-t border-slate-100">
                <td className="py-1.5 whitespace-nowrap text-slate-500">
                  {timeFormat.format(new Date(e.occurred_at))}
                </td>
                <td className="py-1.5">
                  <button
                    type="button"
                    onClick={() =>
                      onPick(
                        e.user_id !== null
                          ? { userId: e.user_id, name: who(e) }
                          : { visitorId: e.visitor_id, name: who(e) }
                      )
                    }
                    className={
                      e.account
                        ? "font-medium text-slate-800 hover:underline"
                        : "text-slate-400 hover:underline"
                    }
                  >
                    {who(e)}
                  </button>
                </td>
                <td className="py-1.5 text-slate-700">
                  {e.action === "page_view" ? "페이지 보기" : `누름 · ${e.label ?? ""}`}
                </td>
                <td className="max-w-xs truncate py-1.5 font-mono text-xs text-slate-500">
                  {e.path}
                </td>
                <td className="py-1.5 font-mono text-xs whitespace-nowrap">
                  {e.source ? (
                    <>
                      <button
                        type="button"
                        title="이 출처만 보기"
                        onClick={() =>
                          onPick({ source: e.source!, name: `출처 ${e.source!.slice(0, 6)}` })
                        }
                        className="text-slate-500 hover:underline"
                      >
                        {e.source.slice(0, 6)}
                      </button>
                      <button
                        type="button"
                        title="이 출처 빼고 보기"
                        onClick={() =>
                          onPick({
                            excludeSource: e.source!,
                            name: `출처 ${e.source!.slice(0, 6)}`,
                          })
                        }
                        className="ml-1 text-slate-300 hover:text-red-500"
                      >
                        빼기
                      </button>
                    </>
                  ) : (
                    <span className="text-slate-300">-</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

function ErrorNote({ message }: { message: string }) {
  return (
    <p className="rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-600">
      {message}
    </p>
  )
}

export default function AdminStatsActivityPage() {
  const [accounts, setAccounts] = useState<AccountPresence[] | null>(null)
  const [events, setEvents] = useState<VisitorEventRow[] | null>(null)
  const [filter, setFilterState] = useState<Filter>(null)
  // 거르기를 바꿀 때마다 세대를 올린다 — "전체 보기"는 값이 늘 null이라 값으로는 옛 요청과 구분이 안 된다.
  const filterGen = useRef(0)
  const setFilter = (f: Filter) => {
    filterGen.current += 1
    setEvents(null) // 다른 사람으로 바꿀 땐 앞 목록을 지우고 기다린다(30초 갱신 땐 그대로 둔다)
    setFilterState(f)
  }
  // 두 요청은 따로 실패·회복한다 — 오류를 하나로 두면 한쪽 성공이 다른 쪽 오류를 지운다.
  const [accountsError, setAccountsError] = useState<string | null>(null)
  const [eventsError, setEventsError] = useState<string | null>(null)

  // 접속 중(최근 5분)은 시간이 지나면 바뀐다 — 열어 둔 화면도 30초마다 다시 읽는다.
  const [tick, setTick] = useState(0)
  useEffect(() => {
    const id = window.setInterval(() => setTick((t) => t + 1), REFRESH_MS)
    return () => window.clearInterval(id)
  }, [])

  // 30초 갱신 응답이 역순으로 오면 옛 접속 상태가 덮는다 — 나중에 보낸 요청의 응답만 쓴다.
  const accountsSent = useRef(0)
  const accountsShown = useRef(0)
  useEffect(() => {
    const seq = ++accountsSent.current
    getVisitorAccounts()
      .then((rows) => {
        if (seq <= accountsShown.current) return
        accountsShown.current = seq
        setAccounts(rows)
        setAccountsError(null) // 잠깐 끊겼다 다음 갱신이 되면 오류 표시를 거둔다
      })
      .catch((e: Error) => seq > accountsShown.current && setAccountsError(e.message))
  }, [tick])

  // 응답은 같은 세대(거르기를 안 바꿈)이고, 이미 반영한 것보다 나중에 보낸 요청일 때만 쓴다. 요청마다 앞
  // 응답을 버리면 30초 갱신이 느린 응답을 계속 버려 화면이 "불러오는 중"에 머물고, 늦게 온 옛 응답은 덮는다.
  const sentSeq = useRef(0)
  const shownSeq = useRef(0)
  useEffect(() => {
    const sent = filter
    const gen = filterGen.current
    const seq = ++sentSeq.current
    const fresh = () => filterGen.current === gen && seq > shownSeq.current
    getVisitorEvents({
      userId: sent?.userId,
      visitorId: sent?.visitorId,
      membersOnly: sent?.membersOnly,
      source: sent?.source,
      excludeSource: sent?.excludeSource,
    })
      .then((rows) => {
        if (!fresh()) return
        shownSeq.current = seq
        setEvents(rows)
        setEventsError(null)
      })
      .catch((e: Error) => fresh() && setEventsError(e.message))
  }, [filter, tick])

  return (
    <div className="space-y-4">
      {accountsError && <ErrorNote message={accountsError} />}
      {accounts && <AccountsSection accounts={accounts} onPick={setFilter} />}
      {eventsError && <ErrorNote message={eventsError} />}
      <EventsSection events={events} filter={filter} onPick={setFilter} />
      <p className="text-xs text-slate-500">
        본 페이지와 누른 버튼의 이름·이동한 링크 주소만 남기고(화면 글자·입력한 글은 남기지 않음),
        90일이 지나면 자동으로 지워져요. 접속 중은 최근 5분 안에 기록이 있는 계정이에요. 관리자
        화면(/admin) 방문은 남기지 않아요. 출처는 접속 IP를 되돌릴 수 없게 바꾼 값이라, 방문자 ID를
        바꿔 가며 보낸 기록도 같은 출처로 묶여요(같은 와이파이·회사망은 여러 사람이 한 출처일 수
        있어요).
      </p>
    </div>
  )
}
