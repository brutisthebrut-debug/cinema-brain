"""Diary-only taste signals.

Builds a personal taste graph from diary entries alone (stars + one line),
so a person can be bootstrapped without a Letterboxd export. Each diary
entry becomes one signal for ``build_personal_taste_graph``. Graphs are
always built per person and never merged: pass one person's entries and the
resulting graph is tagged with that person.

Guardrails, matching the repo's rules:
- Entries with ``completed=False`` are excluded from taste signals. They are
  kept as outcome evidence only; an unfinished film says nothing about taste.
- Entries with ``glad_watched=False`` carry ``max_signal_strength=0.0`` so a
  film the viewer was not glad they watched can never create positive
  affinity, however high the stars were.
- Entries with ``fit_the_moment=False`` are included but flagged. Moment fit
  never silently becomes permanent taste; the mismatch is reported.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterable

from .personal_taste_graph import build_personal_taste_graph
from .taste import NEGATIVE_WORDS, POSITIVE_WORDS

DIARY_SIGNAL_VERSION = "diary-signals-1.0.0"
LIKED_STARS = 4.0


def _explicit_sentiment(note: str | None) -> float:
    """Score a diary note with the same word lists as taste.infer_traits."""
    if not note:
        return 0.0
    normalized = re.sub(r"\s+", " ", note.lower()).strip()
    has_negative = any(word in normalized for word in NEGATIVE_WORDS)
    has_positive = any(word in normalized for word in POSITIVE_WORDS)
    if has_negative:
        return -0.25
    if has_positive:
        return 0.25
    return 0.0


def diary_entry_to_signal(entry: dict[str, Any]) -> dict[str, Any] | None:
    """Convert one diary entry into a taste-graph signal, or None to exclude it.

    Entry shape: ``person``, ``film_key``, ``stars`` (1-5), ``note``,
    ``watched_at``, ``completed``, ``glad_watched``, ``fit_the_moment``.
    """
    film_key = str(entry.get("film_key", "")).strip()
    if not film_key:
        return None
    stars = entry.get("stars")
    if stars is None:
        return None
    stars = float(stars)
    if not 0.5 <= stars <= 5.0:
        raise ValueError("diary stars must be between 0.5 and 5.0")
    if entry.get("completed") is False:
        # Unfinished films are outcome evidence only, never taste signals.
        return None

    signal: dict[str, Any] = {
        "film_key": film_key,
        "rating": stars,
        "liked": stars >= LIKED_STARS,
        "watch_count": 1,
        "explicit_sentiment": _explicit_sentiment(entry.get("note")),
        "source_types": ["diary"],
        "person": entry.get("person"),
        "note": entry.get("note"),
        "watched_at": entry.get("watched_at"),
        "completed": entry.get("completed"),
        "glad_watched": entry.get("glad_watched"),
        "fit_the_moment": entry.get("fit_the_moment"),
    }
    if entry.get("glad_watched") is False:
        signal["max_signal_strength"] = 0.0
    return signal


def build_diary_taste_graph(
    reviewed_profiles: dict[str, Any],
    entries: Iterable[dict[str, Any]],
    person: str,
) -> dict[str, Any]:
    """Build one person's taste graph from their diary entries only."""
    signals: list[dict[str, Any]] = []
    excluded_not_completed = 0
    moment_mismatch: list[str] = []
    for entry in entries:
        if entry.get("person") not in (None, person):
            continue
        signal = diary_entry_to_signal(entry)
        if signal is None:
            if entry.get("completed") is False:
                excluded_not_completed += 1
            continue
        signals.append(signal)
        if entry.get("fit_the_moment") is False:
            moment_mismatch.append(str(entry.get("film_key")))

    graph = build_personal_taste_graph(reviewed_profiles, signals)
    graph["person"] = person
    graph["diary_entry_count"] = len(signals) + excluded_not_completed
    graph["diary_signal_count"] = len(signals)
    graph["excluded_not_completed"] = excluded_not_completed
    graph["moment_mismatch_film_keys"] = sorted(set(moment_mismatch))
    graph["model_version"] = DIARY_SIGNAL_VERSION
    return graph


def build_diary_taste_graph_file(
    profiles_path: Path,
    entries_path: Path,
    person: str,
    output_path: Path,
) -> dict[str, Any]:
    profiles = json.loads(profiles_path.read_text(encoding="utf-8"))
    entries = json.loads(entries_path.read_text(encoding="utf-8"))
    if isinstance(entries, dict):
        entries = entries.get("entries", [])
    graph = build_diary_taste_graph(profiles, entries, person)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(graph, indent=2, ensure_ascii=False), encoding="utf-8")
    return graph
