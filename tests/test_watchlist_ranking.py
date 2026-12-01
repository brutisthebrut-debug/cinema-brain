import sqlite3
from pathlib import Path

from cinema_brain.learning import ensure_schema
from cinema_brain.watchlist_ranking import (
    legacy_score,
    load_watchlist_films,
    rank_watchlist,
    refresh_watchlist,
)


def _db(tmp_path: Path) -> Path:
    db_path = tmp_path / "test.db"
    ensure_schema(db_path)
    conn = sqlite3.connect(db_path)
    conn.executemany(
        """
        INSERT INTO films
            (film_key, name, year, watched, rating, liked, watchlist, list_count)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            ("title:profiled:2020", "Profiled", 2020, 0, 4.5, 1, 1, 3),
            ("title:unprofiled:2021", "Unprofiled", 2021, 0, 5.0, 1, 1, 1),
            ("title:watched:2019", "Watched", 2019, 1, 5.0, 1, 0, 0),
            ("title:not-watchlist:2018", "Not Watchlist", 2018, 0, 4.0, 0, 0, 0),
        ],
    )
    conn.commit()
    conn.close()
    return db_path


def _graph():
    return {
        "model_version": "test-graph",
        "traits": {
            "warmth": {"affinity": 0.9, "confidence": 0.9, "status": "learned"},
            "nostalgia": {"affinity": 0.8, "confidence": 0.8, "status": "learned"},
        },
    }


def _profiles():
    return {
        "version": "test-corpus",
        "registry_version": "test-registry",
        "films": [
            {
                "film_key": "title:profiled:2020",
                "title": "Profiled",
                "year": 2020,
                "traits": [
                    {"trait_id": "warmth", "value": 0.9, "confidence": 0.9, "rationale": "t"},
                    {"trait_id": "nostalgia", "value": 0.8, "confidence": 0.9, "rationale": "t"},
                ],
            },
            {
                "film_key": "title:not-watchlist:2018",
                "title": "Not Watchlist",
                "year": 2018,
                "traits": [
                    {"trait_id": "warmth", "value": 0.9, "confidence": 0.9, "rationale": "t"},
                    {"trait_id": "nostalgia", "value": 0.8, "confidence": 0.9, "rationale": "t"},
                ],
            },
        ],
    }


def test_legacy_score_matches_shortlist_formula():
    assert legacy_score(4.5, 1, 3) == 4.5 * 2.0 + 1.5 + 3 * 0.25
    assert legacy_score(None, 0, 0) == 0.0
    assert legacy_score(5.0, 0, 1) == 10.25


def test_load_watchlist_films_only_unwatched_watchlist(tmp_path):
    films = load_watchlist_films(_db(tmp_path))
    assert [film["title"] for film in films] == ["Unprofiled", "Profiled"]
    assert films[0]["legacy_score"] == 5.0 * 2.0 + 1.5 + 1 * 0.25
    assert films[1]["legacy_score"] == 4.5 * 2.0 + 1.5 + 3 * 0.25


def test_rank_watchlist_scores_profiled_and_cold_starts_unprofiled(tmp_path):
    result = rank_watchlist(_db(tmp_path), _graph(), [_profiles()])
    assert result["watchlist_count"] == 2
    assert result["profiled_count"] == 1
    assert [film["title"] for film in result["recommendations"]] == ["Profiled"]
    assert [film["title"] for film in result["cold_start_recommendations"]] == [
        "Unprofiled"
    ]
    cold = result["cold_start_recommendations"][0]
    assert cold["decision"] == "cold_start"
    assert cold["cold_start"] is True
    assert cold["abstention_reasons"] == ["no_canonical_profile"]
    assert cold["fallback_score"] == 5.0 * 2.0 + 1.5 + 1 * 0.25
    assert result["cold_start_count"] == 1


def test_rank_watchlist_excludes_non_watchlist_recommendations(tmp_path):
    result = rank_watchlist(_db(tmp_path), _graph(), [_profiles()])
    titles = [film["title"] for film in result["recommendations"]]
    assert "Not Watchlist" not in titles


def test_rank_watchlist_limit_applies_to_combined_picks(tmp_path):
    result = rank_watchlist(_db(tmp_path), _graph(), [_profiles()], limit=1)
    assert len(result["recommendations"]) + len(result["cold_start_recommendations"]) == 1
    assert result["recommendations"][0]["title"] == "Profiled"


def test_refresh_watchlist_dry_run_reports_without_writing(tmp_path):
    db_path = _db(tmp_path)

    def fake_fetch(url: str) -> bytes:
        return (
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b"<rss version=\"2.0\"><channel><title>dmarlin</title></channel></rss>"
        )

    report = refresh_watchlist(
        db_path,
        username="dmarlin",
        dry_run=True,
        fetcher=fake_fetch,
    )
    assert report.dry_run is True
    assert report.feed_url == "https://letterboxd.com/dmarlin/rss/"
    assert report.fetched_items == 0
