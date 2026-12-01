import json
import sqlite3
from pathlib import Path

import pytest

from cinema_brain.learning import ensure_schema
from cinema_brain.tv_recommendations import (
    load_tv_corpus,
    movie_dna,
    recommend_tv,
    score_tv_series,
)
from cinema_brain.wikidata_provider import TVLookup, WikidataTVProvider

CORPUS = Path("config/tv_candidate_corpus_v1.json")


def _db(tmp_path: Path) -> Path:
    db_path = tmp_path / "test.db"
    ensure_schema(db_path)
    conn = sqlite3.connect(db_path)
    conn.executemany(
        """
        INSERT INTO films
            (film_key, name, year, watched, rating, watch_count)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        [
            ("title:blade-runner:1982", "Blade Runner", 1982, 1, 5.0, 2),
            ("title:the-thing:1982", "The Thing", 1982, 1, 4.5, 1),
            ("title:elf:2003", "Elf", 2003, 1, 3.0, 1),
        ],
    )
    conn.executemany(
        """
        INSERT INTO film_metadata
            (film_key, provider, title, year, confidence, genres_json, directors_json, retrieved_at, payload_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                "title:blade-runner:1982", "wikidata", "Blade Runner", 1982, 0.95,
                json.dumps(["science fiction", "thriller"]),
                json.dumps(["Ridley Scott"]),
                "2026-11-30T00:00:00+00:00",
                "{}",
            ),
            (
                "title:the-thing:1982", "wikidata", "The Thing", 1982, 0.95,
                json.dumps(["horror", "science fiction"]),
                json.dumps(["John Carpenter"]),
                "2026-11-30T00:00:00+00:00",
                "{}",
            ),
        ],
    )
    conn.commit()
    conn.close()
    return db_path


def _profiles():
    return {
        "films": [
            {
                "film_key": "title:blade-runner:1982",
                "title": "Blade Runner",
                "year": 1982,
                "traits": [
                    {"trait_id": "dread", "value": 0.9, "confidence": 1.0},
                    {"trait_id": "isolation", "value": 0.8, "confidence": 1.0},
                ],
            }
        ]
    }


def test_load_tv_corpus():
    corpus = load_tv_corpus(CORPUS)
    assert len(corpus["series"]) == 18
    assert all(item["series_key"].startswith("tv:") for item in corpus["series"])


def test_movie_dna_from_top_rated_films(tmp_path):
    dna = movie_dna(_db(tmp_path), [_profiles()], min_rating=4.0, limit=10)
    assert dna["film_count"] == 2
    assert [film["title"] for film in dna["top_films"]] == ["Blade Runner", "The Thing"]
    assert dna["directors"] == {"Ridley Scott": 1, "John Carpenter": 1}
    assert dna["genres"]["science fiction"] == 2
    assert dna["traits"] == {"dread": 1, "isolation": 1}
    assert dna["era_median"] == 1982


def test_movie_dna_without_profiles_has_no_traits(tmp_path):
    dna = movie_dna(_db(tmp_path), min_rating=4.0)
    assert dna["traits"] == {}
    assert dna["directors"]["Ridley Scott"] == 1


def test_score_tv_series_weights_shared_dna():
    dna = {
        "directors": {"Ridley Scott": 1},
        "genres": {"science fiction": 2, "thriller": 1},
        "traits": {"dread": 1, "isolation": 1},
        "era_median": 1982,
    }
    series = {
        "series_key": "tv:raised-by-wolves:2020",
        "title": "Raised by Wolves",
        "year": 2020,
        "creators": ["Ridley Scott"],
        "genres": ["science fiction", "drama"],
        "themes": ["isolation", "existential_dread"],
        "tone": "bleak, philosophical",
    }
    scored = score_tv_series(dna, series)
    # 1 director x3 + 1 genre x1 + 1 trait x1.5 + era 2020 vs 1982 (38y) x0
    assert scored["score"] == pytest.approx(5.5)
    assert scored["shared_directors"] == ["Ridley Scott"]
    assert scored["shared_genres"] == ["science fiction"]
    assert scored["shared_traits"] == ["isolation"]
    assert scored["era_score"] == 0.0
    assert len(scored["reasons"]) == 3


def test_score_tv_series_era_proximity():
    dna = {"directors": {}, "genres": {}, "traits": {}, "era_median": 1982}
    close = score_tv_series(dna, {"title": "Close", "year": 1990, "creators": [], "genres": [], "themes": []})
    near = score_tv_series(dna, {"title": "Near", "year": 2000, "creators": [], "genres": [], "themes": []})
    far = score_tv_series(dna, {"title": "Far", "year": 2020, "creators": [], "genres": [], "themes": []})
    assert close["era_score"] == 1.0
    assert near["era_score"] == 0.5
    assert far["era_score"] == 0.0


def test_recommend_tv_ranks_by_shared_dna(tmp_path):
    dna = movie_dna(_db(tmp_path), [_profiles()], min_rating=4.0)
    corpus = load_tv_corpus(CORPUS)
    result = recommend_tv(dna, corpus, top_n=3)
    assert result["candidate_count"] == 18
    assert len(result["recommendations"]) == 3
    scores = [item["score"] for item in result["recommendations"]]
    assert scores == sorted(scores, reverse=True)
    assert all(item["reasons"] for item in result["recommendations"])
    assert result["recommendations"][0]["recommendation_rank"] == 1


def _fake_requester():
    def entity(entity_id, label, types, year, genres=None, creators=None):
        claims = {
            "P31": [
                {"mainsnak": {"datavalue": {"value": {"entity-type": "item", "id": t}}}}
                for t in types
            ],
            "P577": [
                {"mainsnak": {"datavalue": {"value": {"time": f"+{year}-01-01T00:00:00Z"}}}}
            ],
        }
        if genres:
            claims["P136"] = [
                {"mainsnak": {"datavalue": {"value": {"entity-type": "item", "id": g}}}}
                for g in genres
            ]
        if creators:
            claims["P170"] = [
                {"mainsnak": {"datavalue": {"value": {"entity-type": "item", "id": c}}}}
                for c in creators
            ]
        return {
            "id": entity_id,
            "labels": {"en": {"value": label}},
            "claims": claims,
        }

    series = entity("Q123", "Raised by Wolves", ["Q5398426"], 2020, ["Q201658"], ["Q103889"])
    film = entity("Q456", "Blade Runner", ["Q11424"], 1982)
    genre = entity("Q201658", "science fiction", [], 0)
    creator = entity("Q103889", "Ridley Scott", [], 0)
    entities = {"Q123": series, "Q456": film, "Q201658": genre, "Q103889": creator}

    def requester(url: str) -> dict:
        if "wbsearchentities" in url:
            if "Raised" in url:
                return {"search": [{"id": "Q123"}]}
            return {"search": [{"id": "Q456"}]}
        if "wbgetentities" in url:
            return {"entities": {k: v for k, v in entities.items() if k in url}}
        raise AssertionError(f"unexpected url: {url}")

    return requester


def test_wikidata_tv_provider_accepts_tv_series():
    provider = WikidataTVProvider(requester=_fake_requester(), retries=0)
    result = provider.fetch_tv(TVLookup(series_key="tv:raised-by-wolves:2020", title="Raised by Wolves", year=2020))
    assert result is not None
    assert result.series_key == "tv:raised-by-wolves:2020"
    assert result.title == "Raised by Wolves"
    assert result.year == 2020
    assert result.genres == ("science fiction",)
    assert result.creators == ("Ridley Scott",)
    assert result.confidence >= 0.9


def test_wikidata_tv_provider_rejects_film_entities():
    provider = WikidataTVProvider(requester=_fake_requester(), retries=0)
    result = provider.fetch_tv(TVLookup(series_key="tv:blade-runner:1982", title="Blade Runner", year=1982))
    assert result is None
