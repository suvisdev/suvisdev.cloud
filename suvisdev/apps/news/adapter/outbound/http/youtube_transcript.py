"""유튜브 자막 어댑터 (12-17) — 영상·팟캐스트 인사이트용.

자막은 요약 모델에 넘기기만 하고 저장·노출하지 않는다(아침 메일 풀이가 원문 페이지를 읽는 것과 같은 원칙).
youtube-transcript-api 는 동기(requests)라 스레드에서 돌리고 시간 제한을 건다.
영상에 자막이 없으면 None(요약은 설명글로), 막힘·네트워크처럼 지금만 안 되는 것은 TranscriptUnavailableError —
12-17 첫 수집에서 28건을 한꺼번에 요청해 유튜브가 노트북 IP를 막았다(IpBlocked).
"""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Callable

from youtube_transcript_api import (
    AgeRestricted,
    InvalidVideoId,
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
    VideoUnplayable,
    YouTubeTranscriptApi,
)

from news.app.ports.output.news_source_ports import TranscriptPort, TranscriptUnavailableError

logger = logging.getLogger(__name__)

LANGUAGES = ["ko", "en"]
# 영상 자체에 쓸 자막이 없다 — 다시 해도 같다
_NO_TRANSCRIPT = (
    AgeRestricted,
    InvalidVideoId,
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
    VideoUnplayable,
)
_VIDEO_ID = re.compile(r"(?:[?&]v=|youtu\.be/)([\w-]{11})")


def video_id(url: str) -> str | None:
    match = _VIDEO_ID.search(url)
    return match.group(1) if match else None


class YoutubeTranscriptReader(TranscriptPort):
    def __init__(
        self,
        timeout: float = 30.0,
        api_factory: Callable[[], YouTubeTranscriptApi] = YouTubeTranscriptApi,
    ) -> None:
        self._timeout = timeout
        self._api_factory = api_factory

    async def fetch(self, url: str) -> str | None:
        vid = video_id(url)
        if vid is None:
            return None
        try:
            text = await asyncio.wait_for(asyncio.to_thread(self._read, vid), self._timeout)
        except _NO_TRANSCRIPT as e:
            logger.info("[news] 자막 없음 %s: %s", vid, type(e).__name__)
            return None
        except Exception as e:  # IP 막힘·네트워크·시간 초과
            raise TranscriptUnavailableError(f"{vid}: {type(e).__name__}") from e
        return text or None

    def _read(self, vid: str) -> str:
        # 인스턴스가 requests 세션을 쥐어 스레드마다 새로 만든다(라이브러리 안내)
        fetched = self._api_factory().fetch(vid, languages=LANGUAGES)
        return " ".join(" ".join(s.text.split()) for s in fetched).strip()
