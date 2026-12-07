"""영화 RAG 색인 문서(hub_knowledge `mova_movie`의 content) — 모든 색인 경로가 이 함수로 만든다(2026-12-07).

예전에는 색인 경로 네 곳이 형식을 따로 만들어 줄거리가 맨 앞인 문서와 맨 뒤(`줄거리:`)인 문서가
섞여 있었다. 같은 3,496편을 형식만 바꿔 잰 결과(MOVA_RETRIEVAL_RUNLOG 12-07) 줄거리를 맨 앞에 둔
이 형식이 가장 좋았다. 임베딩 문장은 `제목\\n{결과}`다(HubRagInteractor.ingest_movie).
`cast`는 크레딧 순서로 넘긴다 — 앞 5명만 쓰므로 이름순이면 주연이 빠진다.
"""

from __future__ import annotations

from collections.abc import Sequence


def movie_rag_content(
    *,
    synopsis: str | None,
    genres: Sequence[str],
    cast: Sequence[str],
    directors: Sequence[str] = (),
    release_year: int | None = None,
) -> str:
    lines = [synopsis.strip()] if synopsis and synopsis.strip() else []
    if genres:
        lines.append(f"장르: {', '.join(genres)}")
    if cast:
        lines.append(f"출연: {', '.join(cast[:5])}")
    if directors:
        lines.append(f"감독: {', '.join(directors)}")
    if release_year:
        lines.append(f"개봉: {release_year}")
    return "\n".join(lines)
