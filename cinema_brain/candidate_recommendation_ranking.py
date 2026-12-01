from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from cinema_brain.canonical_taste_scoring import score_canonical_films
from cinema_brain.ingest import film_identity

MIN_ACTIVE_TRAITS = 2
MIN_TRAIT_COVERAGE = 0.50
MIN_CONFIDENCE = 0.15


def _identity_key(title: str, year: int) -> str:
    return film_identity({"name": title, "year": str(year)})[0]


def load_watched_film_keys(db_path: Path) -> set[str]:
    """Return stable title/year keys for films marked watched in the canonical database."""
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    try:
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(films)").fetchall()
        }
        title_column = "name" if "name" in columns else "title"
        if title_column not in columns or "year" not in columns or "watched" not in columns:
            raise ValueError("films table must contain title/name, year, and watched columns")
        rows = connection.execute(
            f"SELECT {title_column} AS title, year FROM films WHERE watched = 1"
        ).fetchall()
        return {
            _identity_key(str(row["title"]), int(row["year"]))
            for row in rows
            if row["title"] and row["year"] is not None
        }
    finally:
        connection.close()


def rank_eligible_candidates(
    corpus: dict[str, Any],
    taste_graph: dict[str, Any],
    *,
    watched_film_keys: set[str] | None = None,
    require_learned_traits: bool = True,
    include_cold_start: bool = False,
    cold_start_scores: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Rank unwatched corpus films against a taste graph.

    Films abstain when evidence is thin. Two improvements over a plain
    abstain: films whose active traits are ALL provisional abstain with
    ``provisional_evidence_only`` (unless ``require_learned_traits`` is
    False), and when ``include_cold_start`` is set, abstained films that carry
    a fallback score in ``cold_start_scores`` (for example the legacy
    watchlist score) are returned separately as flagged cold-start
    recommendations, ranked after the confident recommendations.
    """
    watched = watched_film_keys or set()
    eligible = [film for film in corpus.get("films", []) if film["film_key"] not in watched]
    excluded = [film for film in corpus.get("films", []) if film["film_key"] in watched]

    scored = score_canonical_films(
        {
            "version": corpus.get("version"),
            "registry_version": corpus.get("registry_version"),
            "films": eligible,
        },
        taste_graph,
    )

    recommendations: list[dict[str, Any]] = []
    abstentions: list[dict[str, Any]] = []
    for film in scored["films"]:
        reasons: list[str] = []
        if film["active_trait_count"] < MIN_ACTIVE_TRAITS:
            reasons.append("too_few_active_traits")
        if film["trait_coverage"] < MIN_TRAIT_COVERAGE:
            reasons.append("insufficient_trait_coverage")
        if film["confidence"] < MIN_CONFIDENCE:
            reasons.append("low_confidence")
        if (
            require_learned_traits
            and film["active_trait_count"] > 0
            and film.get("provisional_trait_count", 0) >= film["active_trait_count"]
        ):
            reasons.append("provisional_evidence_only")

        record = dict(film)
        record["decision"] = "abstain" if reasons else "recommend"
        record["abstention_reasons"] = reasons
        if reasons:
            abstentions.append(record)
        else:
            recommendations.append(record)

    recommendations.sort(
        key=lambda item: (item["taste_score"], item["confidence"], item["title"]),
        reverse=True,
    )
    for rank, film in enumerate(recommendations, start=1):
        film["recommendation_rank"] = rank

    cold_start: list[dict[str, Any]] = []
    cold_start_keys: set[str] = set()
    if include_cold_start and cold_start_scores:
        for film in abstentions:
            fallback = cold_start_scores.get(film["film_key"])
            if fallback is None:
                continue
            record = dict(film)
            record["decision"] = "cold_start"
            record["cold_start"] = True
            record["fallback_score"] = float(fallback)
            cold_start.append(record)
            cold_start_keys.add(film["film_key"])
        cold_start.sort(
            key=lambda item: (item["fallback_score"], item["taste_score"], item["title"]),
            reverse=True,
        )
        for offset, film in enumerate(cold_start, start=len(recommendations) + 1):
            film["recommendation_rank"] = offset
        abstentions = [film for film in abstentions if film["film_key"] not in cold_start_keys]

    return {
        "version": "0.3.0",
        "model_version": scored["model_version"],
        "taste_model_version": scored.get("taste_model_version"),
        "corpus_version": corpus.get("version"),
        "registry_version": corpus.get("registry_version"),
        "candidate_count": len(corpus.get("films", [])),
        "watched_excluded_count": len(excluded),
        "eligible_count": len(eligible),
        "recommended_count": len(recommendations),
        "abstained_count": len(abstentions),
        "cold_start_count": len(cold_start),
        "watched_exclusions": [
            {"film_key": film["film_key"], "title": film["title"], "year": film["year"]}
            for film in excluded
        ],
        "recommendations": recommendations,
        "abstentions": abstentions,
        "cold_start_recommendations": cold_start,
    }


def rank_eligible_candidates_file(
    corpus_path: Path,
    taste_graph_path: Path,
    db_path: Path,
    output_path: Path,
) -> dict[str, Any]:
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    graph = json.loads(taste_graph_path.read_text(encoding="utf-8"))
    result = rank_eligible_candidates(
        corpus,
        graph,
        watched_film_keys=load_watched_film_keys(db_path),
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result
