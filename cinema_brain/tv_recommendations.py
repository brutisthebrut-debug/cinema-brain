"""TV recommendations from the movies a person rates highest.

The DNA of the top-rated watched films (directors, genres, strong canonical
traits, era) is matched against a candidate corpus of real television series
(see ``config/tv_candidate_corpus_v1.json``). Series metadata can be verified
against Wikidata with :class:`cinema_brain.wikidata_provider.WikidataTVProvider`,
which applies the same strict matching as the film provider, so TV picks
never come from invented data.
"""

from __future__ import annotations

import json
import sqlite3
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

DIRECTOR_WEIGHT = 3.0
GENRE_WEIGHT = 1.0
TRAIT_WEIGHT = 1.5
ERA_CLOSE_WEIGHT = 1.0
ERA_NEAR_WEIGHT = 0.5
STRONG_TRAIT_MIN_VALUE = 0.7


def load_tv_corpus(path: Path) -> dict[str, Any]:
    """Load and validate a TV candidate corpus document."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    series = raw.get("series", [])
    keys = [item.get("series_key") for item in series]
    if len(keys) != len(set(keys)):
        raise ValueError("tv corpus has duplicate series_key values")
    for item in series:
        for field in ("series_key", "title", "creators", "genres", "themes"):
            if field not in item:
                raise ValueError(f"tv series missing {field}: {item.get('series_key')}")
    return raw


def movie_dna(
    db_path: Path,
    profile_sets: list[dict[str, Any]] | None = None,
    *,
    min_rating: float = 4.0,
    limit: int = 10,
) -> dict[str, Any]:
    """Build the movie DNA of a person's highest-rated watched films.

    Directors and genres come from stored film metadata; strong traits come
    from the canonical profiles of those films when ``profile_sets`` are
    given. Era is the median year of the top films.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT film_key, name, year, rating
            FROM films
            WHERE watched = 1 AND rating IS NOT NULL AND rating >= ?
            ORDER BY rating DESC, watch_count DESC, name ASC
            LIMIT ?
            """,
            (min_rating, limit),
        ).fetchall()
        top_films = [
            {
                "film_key": row["film_key"],
                "title": row["name"],
                "year": row["year"],
                "rating": row["rating"],
            }
            for row in rows
        ]
        keys = [film["film_key"] for film in top_films]
        directors: Counter[str] = Counter()
        genres: Counter[str] = Counter()
        if keys:
            placeholders = ",".join("?" for _ in keys)
            for row in conn.execute(
                f"""
                SELECT directors_json, genres_json FROM film_metadata
                WHERE film_key IN ({placeholders})
                """,
                keys,
            ).fetchall():
                for name in json.loads(row["directors_json"] or "[]"):
                    directors[name] += 1
                for name in json.loads(row["genres_json"] or "[]"):
                    genres[name] += 1
    finally:
        conn.close()

    traits: Counter[str] = Counter()
    for corpus in profile_sets or []:
        for film in corpus.get("films", []):
            if film.get("film_key") not in {item["film_key"] for item in top_films}:
                continue
            for assignment in film.get("traits", []):
                if float(assignment.get("value", 0.0)) >= STRONG_TRAIT_MIN_VALUE:
                    traits[assignment["trait_id"]] += 1

    years = [film["year"] for film in top_films if film["year"]]
    return {
        "film_count": len(top_films),
        "top_films": top_films,
        "directors": dict(directors),
        "genres": dict(genres),
        "traits": dict(traits),
        "era_median": int(statistics.median(years)) if years else None,
    }


def score_tv_series(dna: dict[str, Any], series: dict[str, Any]) -> dict[str, Any]:
    """Score one series against movie DNA, with a reason for every point."""
    shared_directors = sorted(
        set(series.get("creators", [])) & set(dna.get("directors", {}))
    )
    shared_genres = sorted(
        set(series.get("genres", [])) & set(dna.get("genres", {}))
    )
    shared_traits = sorted(
        set(series.get("themes", [])) & set(dna.get("traits", {}))
    )

    score = (
        len(shared_directors) * DIRECTOR_WEIGHT
        + len(shared_genres) * GENRE_WEIGHT
        + len(shared_traits) * TRAIT_WEIGHT
    )
    era_score = 0.0
    era_median = dna.get("era_median")
    year = series.get("year")
    if era_median is not None and year is not None:
        gap = abs(int(year) - int(era_median))
        if gap <= 10:
            era_score = ERA_CLOSE_WEIGHT
        elif gap <= 20:
            era_score = ERA_NEAR_WEIGHT
    score += era_score

    reasons: list[str] = []
    for name in shared_directors:
        reasons.append(f"same director/creator: {name}")
    for name in shared_genres:
        reasons.append(f"shared genre: {name}")
    for name in shared_traits:
        reasons.append(f"shared trait: {name}")
    if era_score:
        reasons.append(f"era close to your top films (median {era_median})")

    return {
        "series_key": series.get("series_key"),
        "title": series.get("title"),
        "year": series.get("year"),
        "creators": series.get("creators", []),
        "genres": series.get("genres", []),
        "tone": series.get("tone"),
        "score": round(score, 3),
        "shared_directors": shared_directors,
        "shared_genres": shared_genres,
        "shared_traits": shared_traits,
        "era_score": era_score,
        "reasons": reasons,
    }


def recommend_tv(
    dna: dict[str, Any],
    corpus: dict[str, Any],
    *,
    top_n: int = 5,
) -> dict[str, Any]:
    """Rank a TV corpus against movie DNA, best shared DNA first."""
    scored = [score_tv_series(dna, series) for series in corpus.get("series", [])]
    scored.sort(
        key=lambda item: (item["score"], len(item["reasons"]), item["title"] or ""),
        reverse=True,
    )
    picks = scored[: max(0, top_n)]
    for rank, item in enumerate(picks, start=1):
        item["recommendation_rank"] = rank
    return {
        "version": "0.3.0",
        "dna_film_count": dna.get("film_count", 0),
        "era_median": dna.get("era_median"),
        "candidate_count": len(scored),
        "recommendations": picks,
    }
