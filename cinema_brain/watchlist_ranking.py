"""Rank Daniel's current Letterboxd watchlist as the recommendation pool.

The watchlist is the candidate pool: films he has not watched yet but wants
to. Films with a canonical profile get a full taste-graph score; films
without one fall back to the legacy watchlist score (rating*2 + liked*1.5 +
list_count*0.25) as a flagged cold-start pick, ranked after the confident
recommendations. Freshness comes from the existing Letterboxd RSS sync
(:func:`cinema_brain.rss_sync.sync_rss`); :func:`refresh_watchlist` is a
thin wrapper that defaults to Daniel's ``dmarlin`` feed.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Callable

from .candidate_recommendation_ranking import rank_eligible_candidates
from .rss_sync import SyncReport, fetch_feed, sync_rss

DEFAULT_USERNAME = "dmarlin"


def legacy_score(rating: float | None, liked: int, list_count: int) -> float:
    """The legacy shortlist score, kept verbatim for cold-start fallback."""
    return (rating or 0.0) * 2.0 + (1.5 if liked else 0.0) + list_count * 0.25


def load_watchlist_films(db_path: Path) -> list[dict[str, Any]]:
    """All unwatched watchlist films, best legacy score first."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT film_key, name, year, rating, liked, list_count
            FROM films
            WHERE watchlist = 1 AND watched = 0
            ORDER BY
                (COALESCE(rating, 0) * 2.0
                 + CASE WHEN liked THEN 1.5 ELSE 0 END
                 + list_count * 0.25) DESC,
                name ASC
            """
        ).fetchall()
    finally:
        conn.close()
    return [
        {
            "film_key": row["film_key"],
            "title": row["name"],
            "year": row["year"],
            "rating": row["rating"],
            "liked": bool(row["liked"]),
            "list_count": row["list_count"],
            "legacy_score": legacy_score(row["rating"], row["liked"], row["list_count"]),
        }
        for row in rows
    ]


def _watched_film_keys(db_path: Path) -> set[str]:
    conn = sqlite3.connect(db_path)
    try:
        return {
            row[0]
            for row in conn.execute("SELECT film_key FROM films WHERE watched = 1")
        }
    finally:
        conn.close()


def rank_watchlist(
    db_path: Path,
    taste_graph: dict[str, Any],
    profile_sets: list[dict[str, Any]],
    *,
    limit: int = 10,
    include_cold_start: bool = True,
) -> dict[str, Any]:
    """Rank the watchlist against a taste graph.

    ``profile_sets`` are corpus documents (each with a ``films`` list) whose
    profiles are the scoring evidence. Watchlist films with no profile in any
    set are cold-start picks ranked by their legacy watchlist score.
    """
    watchlist = load_watchlist_films(db_path)
    watchlist_keys = {film["film_key"] for film in watchlist}
    by_key = {film["film_key"]: film for film in watchlist}

    combined: dict[str, dict[str, Any]] = {}
    for corpus in profile_sets:
        for film in corpus.get("films", []):
            combined.setdefault(film["film_key"], film)
    corpus = {
        "version": "watchlist-pool",
        "registry_version": profile_sets[0].get("registry_version") if profile_sets else None,
        "films": list(combined.values()),
    }

    ranked = rank_eligible_candidates(
        corpus,
        taste_graph,
        watched_film_keys=_watched_film_keys(db_path),
        include_cold_start=include_cold_start,
        cold_start_scores={
            film["film_key"]: film["legacy_score"] for film in watchlist
        },
    )

    recommendations = [
        film for film in ranked["recommendations"]
        if film["film_key"] in watchlist_keys
    ]
    cold_start = [
        film for film in ranked["cold_start_recommendations"]
        if film["film_key"] in watchlist_keys
    ]

    # Watchlist films with no canonical profile at all: cold-start by legacy
    # score, flagged so the caller knows there was no taste evidence.
    profiled_keys = set(combined)
    for film in watchlist:
        if film["film_key"] in profiled_keys:
            continue
        cold_start.append({
            "film_key": film["film_key"],
            "title": film["title"],
            "year": film["year"],
            "taste_score": None,
            "confidence": 0.0,
            "active_trait_count": 0,
            "provisional_trait_count": 0,
            "trait_coverage": 0.0,
            "top_matches": [],
            "top_mismatches": [],
            "all_components": [],
            "decision": "cold_start",
            "abstention_reasons": ["no_canonical_profile"],
            "cold_start": True,
            "fallback_score": film["legacy_score"],
        })
    cold_start.sort(
        key=lambda item: (item["fallback_score"], item["title"] or ""),
        reverse=True,
    )

    for rank, film in enumerate(recommendations, start=1):
        film["recommendation_rank"] = rank
    for offset, film in enumerate(cold_start, start=len(recommendations) + 1):
        film["recommendation_rank"] = offset

    picks = (recommendations + cold_start)[: max(0, limit)]
    return {
        "version": "0.3.0",
        "watchlist_count": len(watchlist),
        "profiled_count": len(watchlist_keys & profiled_keys),
        "recommended_count": len(recommendations),
        "cold_start_count": len(cold_start),
        "recommendations": [film for film in picks if film["decision"] == "recommend"],
        "cold_start_recommendations": [
            film for film in picks if film["decision"] == "cold_start"
        ],
    }


def refresh_watchlist(
    db_path: Path,
    *,
    username: str | None = DEFAULT_USERNAME,
    feed_url: str | None = None,
    dry_run: bool = False,
    fetcher: Callable[[str], bytes] = fetch_feed,
) -> SyncReport:
    """Refresh the watchlist from Daniel's Letterboxd RSS feed (default dmarlin).

    Uses the existing RSS sync; ``dry_run=True`` reports what the feed holds
    without touching the database.
    """
    return sync_rss(
        db_path,
        username=username,
        feed_url=feed_url,
        dry_run=dry_run,
        fetcher=fetcher,
    )
