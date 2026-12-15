"""추천 근거 문장(12-15): 모델 답이 아니라 후보가 들어온 검색에서 만든다."""

from types import SimpleNamespace

from mova.adapter.outbound.llm.intent_extraction import IntentExtractionService
from mova.app.use_cases.recommend_basis import recommendation_basis


def _cand(id_: str, title: str, match_type: str, genres: str) -> SimpleNamespace:
    return SimpleNamespace(id=id_, title=title, match_type=match_type, genres=genres)


def _rec(movie_id: int, title: str) -> SimpleNamespace:
    return SimpleNamespace(movie_id=movie_id, title=title)


_INTENT = {"search_filters": {"must": {"genres": ["스릴러", "액션"], "actors": []}}}


def test_states_matched_genre_and_semantic_basis() -> None:
    catalog = [
        _cand("10", "존 윅 4", "keyword", "액션, 스릴러, 범죄"),
        _cand("20", "치명적이고 아름다운", "semantic", "액션, 스릴러, 공포"),
    ]
    text = recommendation_basis(
        [_rec(10, "존 윅 4"), _rec(20, "치명적이고 아름다운")], catalog, _INTENT
    )
    assert text == (
        "『존 윅 4』는 스릴러·액션 장르가 맞아서, "
        "『치명적이고 아름다운』은 질문 내용과 줄거리·분위기가 비슷해서 골랐어요."
    )


def test_unknown_basis_or_missing_candidate_gives_empty() -> None:
    catalog = [_cand("1", "취향작", "taste", "드라마")]
    assert recommendation_basis([_rec(1, "취향작"), _rec(9, "후보 밖")], catalog, _INTENT) == ""


def test_popular_fallback_is_not_dressed_up() -> None:
    catalog = [_cand("3", "인기작", "popular_fallback", "드라마")]
    text = recommendation_basis([_rec(3, "인기작")], catalog, _INTENT)
    assert "조건에 딱 맞는 영화가 없어" in text


def test_person_words_ending_in_actor_are_not_actor_names() -> None:
    intent = IntentExtractionService().extract(
        "아름다운 여자배우가 나오는 영화인데, 액션 스릴러 장르가 포함된 영화 추천해줘"
    )
    assert intent["search_filters"]["must"]["actors"] == []
    named = IntentExtractionService().extract("송강호 배우 나오는 영화")
    assert "송강호" in named["search_filters"]["must"]["actors"]


def test_looks_words_need_a_person_and_set_gender() -> None:
    from mova.adapter.outbound.llm.intent_extraction import guess_lead_looks

    assert guess_lead_looks("아름다운 여자배우가 나오는 액션 영화") == {"gender": "female"}
    assert guess_lead_looks("잘생긴 남주 나오는 로맨스") == {"gender": "male"}
    assert guess_lead_looks("미남 배우 나오는 영화") == {"gender": "male"}
    assert guess_lead_looks("예쁜 배우 나오는 영화") == {"gender": None}
    assert guess_lead_looks("잘생긴 남자 나오는 영화") == {
        "gender": "male"
    }  # '배우' 없이 남자·여자만
    assert guess_lead_looks("예쁜 여자 나오는 로맨스") == {"gender": "female"}
    assert guess_lead_looks("멋진 남자 나오는 영화") is None  # 캐릭터일 수 있어 외모로 안 봄
    assert guess_lead_looks("아름다운 영화 추천해줘") is None  # 분위기 표현
    assert guess_lead_looks("액션 영화 추천해줘") is None


def test_looks_request_keeps_genres_and_has_no_fake_actor() -> None:
    intent = IntentExtractionService().extract("미남 배우 나오는 로맨스 영화 추천해줘")
    filters = intent["search_filters"]
    assert filters["lead_looks"] == {"gender": "male"}
    assert filters["must"]["actors"] == []
    assert "로맨스" in filters["must"]["genres"]


def test_looks_request_with_plain_man_word_has_no_fake_actor() -> None:
    filters = IntentExtractionService().extract("잘생긴 남자가 나오는 로맨스 영화 추천해줘")[
        "search_filters"
    ]
    assert filters["lead_looks"] == {"gender": "male"}
    assert filters["must"]["actors"] == []


def test_lead_popularity_basis_names_the_lead_and_notice_avoids_judging_looks() -> None:
    from mova.app.use_cases.recommend_basis import looks_notice

    cand = SimpleNamespace(
        id="7", title="아일랜드", match_type="lead_popularity", genres="액션", lead="스칼렛 요한슨"
    )
    text = recommendation_basis([_rec(7, "아일랜드")], [cand], _INTENT)
    assert text == "『아일랜드』는 스칼렛 요한슨 주연이라서 골랐어요."
    notice = looks_notice("female")
    assert "따질 수는 없어요" in notice and "인기가 많은 여배우" in notice
