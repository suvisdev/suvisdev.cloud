"""공개 경로의 요청 본문 크기 상한 — FastAPI 는 본문을 다 읽고 JSON 으로 바꾼 뒤에야 스키마 길이·요청 제한을 본다.

상한 안에서만 읽어 두었다가 앱에 다시 넘긴다. Content-Length 가 크면 읽지 않고, 길이 없이 조각으로 보내도
받은 양이 상한을 넘는 순간 413 으로 끊는다. 작은 본문만 오는 경로(방문 기록)에만 건다."""

from __future__ import annotations

from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class BodySizeLimitMiddleware:
    def __init__(self, app: ASGIApp, *, path_prefixes: tuple[str, ...], max_bytes: int) -> None:
        self.app = app
        self.path_prefixes = path_prefixes
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith(self.path_prefixes):
            await self.app(scope, receive, send)
            return
        too_large = PlainTextResponse("요청 본문이 너무 큽니다.", status_code=413)
        declared = dict(scope["headers"]).get(b"content-length")
        if declared is not None and (not declared.isdigit() or int(declared) > self.max_bytes):
            await too_large(scope, receive, send)
            return
        chunks: list[bytes] = []
        size = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            size += len(chunk)
            if size > self.max_bytes:
                await too_large(scope, receive, send)
                return
            chunks.append(chunk)
            if not message.get("more_body", False):
                break
        body = b"".join(chunks)
        replayed = False

        async def replay() -> Message:
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": body, "more_body": False}
            return await receive()

        await self.app(scope, replay, send)
