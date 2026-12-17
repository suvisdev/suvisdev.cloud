"use client"

import { useEffect, useState } from "react"
import { Server } from "lucide-react"
import { AdminMenuButton } from "./_components/admin-menu-button"
import { AttentionCard } from "./_components/attention-card"
import { OpsControlCard } from "./_components/ops-control-card"
import { getServingServer, type ServingServer } from "@/lib/admin-dashboard-api"

export default function AdminHomePage() {
  const [server, setServer] = useState<ServingServer | null>(null)
  const [serverError, setServerError] = useState(false)

  useEffect(() => {
    getServingServer()
      .then(setServer)
      .catch(() => setServerError(true))
  }, [])

  return (
    <div className="min-h-screen">
      <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 md:px-6 lg:px-8">
        <div className="flex items-center gap-2">
          <AdminMenuButton />
          <div>
            <h1 className="text-base font-bold text-slate-800 md:text-lg">홈</h1>
            <p className="text-xs text-slate-400">SUVIS 운영 현황</p>
          </div>
        </div>
        <div
          className="flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs text-slate-600"
          title={server?.node ? `노드: ${server.node}` : undefined}
        >
          <Server className="h-3.5 w-3.5 text-slate-400" />
          <span>서빙 서버</span>
          <span className="font-semibold text-slate-800">
            {server ? server.machine : serverError ? "확인 실패" : "…"}
          </span>
        </div>
      </header>

      <div className="p-4 md:p-6 lg:p-8">
        <AttentionCard />

        {server && (
          <section className="mb-6 rounded-2xl border border-slate-200 bg-white p-5">
            <h2 className="mb-3 text-sm font-bold text-slate-800">챗봇 LLM 경로</h2>
            <div className="grid gap-3 sm:grid-cols-2">
              {[...new Set(server.chatbots.map((r) => r.chatbot))].map((name) => (
                <div key={name} className="rounded-xl bg-slate-50 px-4 py-3">
                  <p className="mb-1.5 text-xs font-semibold text-slate-800">{name}</p>
                  <ul className="space-y-1">
                    {server.chatbots
                      .filter((r) => r.chatbot === name)
                      .map((r) => (
                        <li key={r.step} className="flex justify-between gap-3 text-xs">
                          <span className="shrink-0 text-slate-400">{r.step}</span>
                          <span className="text-right font-medium text-slate-700">{r.target}</span>
                        </li>
                      ))}
                  </ul>
                </div>
              ))}
            </div>
          </section>
        )}

        <OpsControlCard />
      </div>
    </div>
  )
}
