"""노트북 운영 에이전트(`k8s/ops-agent`)의 `/status`에서 밤 작업 타이머 결과를 읽는다(12-17).

어드민 백엔드(`viewer` admin_ops_router)와 같은 에이전트·토큰을 쓴다 — news는 viewer를 가져다 쓸 수 없어(스타 구조) 따로 부른다.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import httpx

from news.app.ports.output.news_digest_ports import NightJobsPort, NightJobsUnavailableError

TIMEOUT_S = 10.0  # 에이전트가 GPU·Ollama 상태도 같이 모은다(어드민과 같은 제한)


def failed_jobs(timers: Sequence[Mapping[str, object]]) -> list[str]:
    """이 PC에 있는 유닛 중 마지막 실행이 실패했거나 상태를 못 읽은 것의 이름(에이전트의 label).
    안 돈 것·도는 중은 실패가 아니다."""
    failed = []
    for t in timers:
        if not t.get("loaded"):
            continue
        result, status = t.get("result"), t.get("exit_status")
        if t.get("error") or result not in (None, "success") or status not in (None, 0):
            failed.append(str(t.get("label") or t.get("unit")))
    return failed


class OpsAgentNightJobs(NightJobsPort):
    def __init__(self, base_url: str, token: str) -> None:
        self._url = base_url.rstrip("/") + "/status"
        self._token = token

    async def failed_jobs(self) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT_S) as client:
                res = await client.get(self._url, headers={"X-Ops-Token": self._token})
                res.raise_for_status()
                data = res.json()
        except (httpx.HTTPError, ValueError) as e:
            raise NightJobsUnavailableError(type(e).__name__) from e
        timers = data.get("timers", []) if isinstance(data, dict) else []
        return failed_jobs(timers if isinstance(timers, list) else [])
