"""백엔드 시작(main import)이 torch를 올리지 않는다 — 12-16 안 쓰는 관리자 라우터(nlp sentiment·semantic ask) 삭제 회귀 고정.

sentiment 라우터가 torch·transformers를 끌어와 시작 때마다 메모리·시간을 썼다(프론트·백엔드 호출 0).
mova 리뷰 감정분석은 스케줄러·CLI에서 lazy import로 따로 쓴다(review_sentiment_provider).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

_PROBE = """
import sys
import main
paths = {getattr(r, "path", "") for r in main.app.routes}
print("torch" in sys.modules, "/api/nlp/sentiment/analyze" in paths, "/api/ontology/semantic/ask" in paths)
"""


def test_main_import_does_not_load_torch_or_unused_admin_routes() -> None:
    env = {**os.environ, "PYTHONPATH": f"{ROOT}:{ROOT / 'apps'}"}
    out = subprocess.run(
        [sys.executable, "-c", _PROBE],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=True,
    )
    assert out.stdout.split()[-3:] == ["False", "False", "False"]
