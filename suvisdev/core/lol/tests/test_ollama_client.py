"""generate 요청 본문 조립 — num_ctx를 안 주면 ollama 기본 4096으로 근거가 잘린다(2026-09-27)."""

from __future__ import annotations

import sys
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.lol.ollama_client import OllamaClient  # noqa: E402


class BuildBodyTests(unittest.TestCase):
    def test_options_omitted_when_nothing_set(self) -> None:
        body = OllamaClient(model="m")._build_body("q", system=None, temperature=None, num_ctx=None)
        self.assertNotIn("options", body)
        self.assertEqual(body["messages"], [{"role": "user", "content": "q"}])
        self.assertEqual(body["model"], "m")

    def test_temperature_and_num_ctx_go_to_options(self) -> None:
        body = OllamaClient(model="m")._build_body("q", system="s", temperature=0, num_ctx=8192)
        self.assertEqual(body["options"], {"temperature": 0, "num_ctx": 8192})
        self.assertEqual(body["messages"][0], {"role": "system", "content": "s"})

    def test_num_ctx_alone(self) -> None:
        body = OllamaClient(model="m")._build_body("q", system=None, temperature=None, num_ctx=4096)
        self.assertEqual(body["options"], {"num_ctx": 4096})


class UnderstandJsonTests(unittest.TestCase):
    def test_parses_and_retries_once(self) -> None:
        from unittest.mock import patch

        o = OllamaClient(model="m")
        outputs = iter(["그냥 문장", '{"intent":"booking"}'])
        with patch.object(
            OllamaClient, "generate", side_effect=lambda *a, **k: next(outputs)
        ) as gen:
            self.assertEqual(o.understand_json("q"), {"intent": "booking"})
            self.assertEqual(gen.call_count, 2)
            self.assertTrue(gen.call_args.kwargs["json_format"])

    def test_embedded_object_extracted(self) -> None:
        from unittest.mock import patch

        o = OllamaClient(model="m")
        with patch.object(OllamaClient, "generate", return_value='결과: {"a": 1} 끝'):
            self.assertEqual(o.understand_json("q"), {"a": 1})

    def test_json_format_flag_in_body(self) -> None:
        body = OllamaClient(model="m")._build_body(
            "q", system=None, temperature=None, num_ctx=None, json_format=True
        )
        self.assertEqual(body["format"], "json")


if __name__ == "__main__":
    unittest.main()


class PreloadTests(unittest.TestCase):
    def test_preload_loads_without_messages_and_keeps_num_ctx(self) -> None:
        # 빈 messages 면 ollama 는 올리기만 한다. num_ctx 가 실제 호출과 다르면 첫 호출에서 다시 올린다
        import json

        import httpx

        sent = []

        def handler(request: httpx.Request) -> httpx.Response:
            sent.append((str(request.url), json.loads(request.content)))
            return httpx.Response(200, json={"done": True})

        real = httpx.Client
        from unittest.mock import patch

        with patch.object(
            httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handler), **kw)
        ):
            OllamaClient(model="m", base_url="http://o:1/", keep_alive="-1m").preload(num_ctx=2048)
        self.assertEqual(
            sent,
            [
                (
                    "http://o:1/api/chat",
                    {
                        "model": "m",
                        "messages": [],
                        "keep_alive": "-1m",
                        "options": {"num_ctx": 2048},
                    },
                )
            ],
        )


class GenerateErrorTests(unittest.TestCase):
    def test_non_json_200_becomes_client_error(self) -> None:
        """중계기가 200과 HTML을 주면 JSONDecodeError가 그대로 올라가 폴백(Gemini)이 못 잡았다(12-15 점검)."""
        import httpx

        from core.lol.ollama_client import OllamaClientError

        transport = httpx.MockTransport(
            lambda req: httpx.Response(200, text="<html>bad gateway</html>")
        )
        real_client = httpx.Client
        with unittest.mock.patch(
            "core.lol.ollama_client.httpx.Client",
            side_effect=lambda **kw: real_client(transport=transport, **kw),
        ):
            with self.assertRaises(OllamaClientError):
                OllamaClient(model="m").generate("q")
