"""허브 지식 낱말 검색 — 한글은 두 글자씩(바이그램), 영문·숫자는 낱말 그대로 잘라 BM25로 점수를 매긴다(2026-12-08, 홈 AI 하이브리드).

한국어는 조사가 붙어("쿠모니지는"·"쿠모니지의") 띄어쓰기로 자르면 같은 낱말로 안 잡힌다. 형태소 분석기(kiwi)도
재 봤지만 파드 메모리를 약 490MB 더 쓰고 첫 색인에 4초가 걸렸다 — 두 글자 자르기는 메모리가 거의 들지 않고
평가 43문항에서 비슷했다(하이브리드 Hit@6·MRR@6: kiwi 0.907·0.814, 바이그램 0.93·0.79).
BM25는 학습한 모델이 아니라 공식이다 — 질문 낱말이 조각에 몇 번 나오는지(많을수록 덜 오르게), 전체에서
얼마나 드문지(IDF), 조각 길이(긴 조각이 유리하지 않게)만 본다. k1·b는 보통 쓰는 기본값.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence

_WORD = re.compile(r"[0-9a-z]+|[가-힣]+")


def tokenize(text: str) -> list[str]:
    out: list[str] = []
    for word in _WORD.findall(text.lower()):
        if word[0].isascii():
            out.append(word)
        else:
            out += [word[i : i + 2] for i in range(len(word) - 1)] or [word]
    return out


class Bm25Index:
    def __init__(self, docs: Sequence[Sequence[str]], *, k1: float = 1.5, b: float = 0.75) -> None:
        self._tf = [Counter(d) for d in docs]
        self._len = [len(d) for d in docs]
        self._avg = max(sum(self._len) / max(len(docs), 1), 1.0)
        n = len(docs)
        df = Counter(w for tf in self._tf for w in tf)
        # Lucene식 IDF — 절반 넘는 조각에 나오는 낱말도 음수가 되지 않는다.
        self._idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}
        self._k1, self._b = k1, b

    def scores(self, query: Sequence[str]) -> list[float]:
        out = []
        for tf, length in zip(self._tf, self._len, strict=True):
            norm = self._k1 * (1 - self._b + self._b * length / self._avg)
            out.append(
                sum(
                    self._idf[w] * tf[w] * (self._k1 + 1) / (tf[w] + norm) for w in query if w in tf
                )
            )
        return out
