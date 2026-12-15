from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from shared.security.body_limit import BodySizeLimitMiddleware


class _Body(BaseModel):
    text: str


def _client() -> TestClient:
    app = FastAPI()

    @app.post("/limited/x")
    async def limited(body: _Body) -> dict[str, int]:
        return {"n": len(body.text)}

    @app.post("/open")
    async def open_(body: _Body) -> dict[str, int]:
        return {"n": len(body.text)}

    app.add_middleware(BodySizeLimitMiddleware, path_prefixes=("/limited/",), max_bytes=100)
    return TestClient(app)


def test_small_body_passes_and_big_body_is_413():
    c = _client()
    assert c.post("/limited/x", json={"text": "a" * 10}).json() == {"n": 10}
    assert c.post("/limited/x", json={"text": "a" * 200}).status_code == 413
    assert c.post("/open", json={"text": "a" * 200}).json() == {"n": 200}  # 다른 경로는 그대로


def test_chunked_body_without_length_is_cut_at_limit():
    def chunks():
        for _ in range(10):
            yield b'{"text":"' + b"a" * 30 + b'"}'

    r = _client().post("/limited/x", content=chunks(), headers={"content-type": "application/json"})
    assert r.status_code == 413
