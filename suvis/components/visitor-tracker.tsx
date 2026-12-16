"use client"

import { useEffect } from "react"
import { usePathname } from "next/navigation"
import { getOrCreateVisitorId } from "@/lib/visitor-id"
import { pingVisitor, sendVisitorEvents, type VisitorEvent } from "@/lib/visitor-analytics-api"

const HEARTBEAT_MS = 60_000

// 쿠키를 막은 브라우저는 부를 때마다 새 ID가 나온다 — 한 탭 안에서는 처음 만든 ID를 계속 쓴다.
let tabVisitorId: string | null = null
function visitorId(): string {
  tabVisitorId ??= getOrCreateVisitorId()
  return tabVisitorId
}

/** 누른 것의 이름. 화면 글자·aria-label은 쓰지 않는다 — 닉네임·대화 제목처럼 사용자가 쓴 글이 들어갈 수 있어서다
 * (헤더 계정 메뉴의 aria-label에 닉네임이 있다). 링크는 이동한 주소, 버튼은 기록용으로 붙인 data-track-label만,
 * 없으면 "버튼". */
function clickLabel(el: HTMLElement): string {
  if (el instanceof HTMLAnchorElement && el.href) {
    const url = new URL(el.href, location.href)
    return url.origin === location.origin ? `→ ${url.pathname}` : `→ ${url.host}`
  }
  const raw = el.dataset.trackLabel ?? "버튼"
  return raw.replace(/\s+/g, " ").trim().slice(0, 60)
}

/** 방문자 heartbeat(60초, 보일 때만) + 본 페이지·누른 버튼/링크 기록. UI 없음.
 * 사건은 생기는 즉시 하나씩 보낸다 — 모았다 보내면 보낼 때의 로그인 쿠키가 묶음 전체의 계정을 정해,
 * 로그인·로그아웃 직전 행동이 엉뚱한 계정에 붙는다. */
export function VisitorTracker() {
  const pathname = usePathname()

  useEffect(() => {
    const id = visitorId()
    const sendIfVisible = () => {
      if (document.visibilityState === "visible") void pingVisitor(id)
    }
    const onClick = (e: MouseEvent) => {
      const el = (e.target as HTMLElement | null)?.closest<HTMLElement>("a, button, [role=button]")
      if (!el) return
      // 폼 제출 버튼은 아래 submit에서 남긴다(클릭과 둘 다 남지 않게)
      if (el instanceof HTMLButtonElement && el.type === "submit" && el.form) return
      send(id, { action: "click", path: location.pathname, label: clickLabel(el) })
    }
    // 가운데 버튼으로 링크를 새 탭에 열면 click이 아니라 auxclick만 난다(오른쪽 버튼은 메뉴라 뺀다)
    const onAuxClick = (e: MouseEvent) => {
      if (e.button === 1) onClick(e)
    }
    // Enter로 보내는 채팅처럼 클릭 없이 제출되는 폼도 남긴다(requestSubmit은 click을 안 낸다).
    const onSubmit = (e: SubmitEvent) => {
      const form = e.target as HTMLFormElement
      const button =
        (e.submitter as HTMLElement | null) ??
        form.querySelector<HTMLElement>('[type="submit"][data-track-label]')
      // 보낼 수 없는 상태(빈 입력 등)면 제출 버튼이 disabled다 — Enter로 제출 이벤트만 나고 실제로는 안 보낸다
      if (button instanceof HTMLButtonElement && button.disabled) return
      send(id, {
        action: "click",
        path: location.pathname,
        label: button ? clickLabel(button) : "버튼",
      })
    }

    // 다른 사이트에 갔다가 뒤로 가기로 돌아오면(bfcache) 문서·컴포넌트가 그대로 되살아나 경로 변경이 안 난다
    const onPageShow = (e: PageTransitionEvent) => {
      if (!e.persisted) return
      sendIfVisible()
      send(id, { action: "page_view", path: location.pathname })
    }

    sendIfVisible()
    const heartbeat = window.setInterval(sendIfVisible, HEARTBEAT_MS)
    document.addEventListener("visibilitychange", sendIfVisible)
    document.addEventListener("click", onClick, { capture: true })
    document.addEventListener("auxclick", onAuxClick, { capture: true })
    document.addEventListener("submit", onSubmit, { capture: true })
    window.addEventListener("pageshow", onPageShow)
    return () => {
      window.clearInterval(heartbeat)
      document.removeEventListener("visibilitychange", sendIfVisible)
      document.removeEventListener("click", onClick, { capture: true })
      document.removeEventListener("auxclick", onAuxClick, { capture: true })
      document.removeEventListener("submit", onSubmit, { capture: true })
      window.removeEventListener("pageshow", onPageShow)
    }
  }, [])

  useEffect(() => {
    // 주소의 ? 뒤(검색어 등)는 남기지 않는다 — 경로만.
    if (pathname) send(visitorId(), { action: "page_view", path: pathname })
  }, [pathname])

  return null
}

function send(visitorId: string, event: VisitorEvent) {
  void sendVisitorEvents(visitorId, [{ ...event, at: Date.now() }])
}
