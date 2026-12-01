import json
from pathlib import Path

import pytest

from cinema_brain.diary_signals import (
    build_diary_taste_graph,
    build_diary_taste_graph_file,
    diary_entry_to_signal,
)


def _profiles():
    return {
        "version": "test",
        "registry_version": "test",
        "films": [
            {
                "film_key": "title:a:2020",
                "title": "A",
                "year": 2020,
                "traits": [{"trait_id": "warmth", "value": 0.9, "confidence": 0.9}],
            },
            {
                "film_key": "title:b:2021",
                "title": "B",
                "year": 2021,
                "traits": [
                    {"trait_id": "warmth", "value": 0.9, "confidence": 0.9},
                    {"trait_id": "nostalgia", "value": 0.8, "confidence": 0.9},
                ],
            },
        ],
    }


def _entry(person="daniel", film="title:a:2020", stars=5.0, note=None, **overrides):
    entry = {
        "person": person,
        "film_key": film,
        "stars": stars,
        "note": note,
        "watched_at": "2026-12-01",
        "completed": True,
        "glad_watched": True,
        "fit_the_moment": True,
    }
    entry.update(overrides)
    return entry


def test_signal_converts_stars_and_note_sentiment():
    signal = diary_entry_to_signal(_entry(stars=5.0, note="Loved it, great film."))
    assert signal["rating"] == 5.0
    assert signal["liked"] is True
    assert signal["watch_count"] == 1
    assert signal["explicit_sentiment"] == 0.25
    assert signal["source_types"] == ["diary"]

    signal = diary_entry_to_signal(_entry(stars=2.0, note="Boring and bad."))
    assert signal["rating"] == 2.0
    assert signal["liked"] is False
    assert signal["explicit_sentiment"] == -0.25

    signal = diary_entry_to_signal(_entry(stars=3.0, note=None))
    assert signal["explicit_sentiment"] == 0.0


def test_signal_rejects_bad_stars_and_missing_film():
    with pytest.raises(ValueError, match="stars"):
        diary_entry_to_signal(_entry(stars=6.0))
    assert diary_entry_to_signal(_entry(film="")) is None
    assert diary_entry_to_signal(_entry(stars=None)) is None


def test_not_completed_entries_are_excluded():
    assert diary_entry_to_signal(_entry(completed=False)) is None
    graph = build_diary_taste_graph(
        _profiles(), [_entry(completed=False)], "daniel"
    )
    assert graph["diary_signal_count"] == 0
    assert graph["excluded_not_completed"] == 1
    assert graph["traits"] == {}


def test_glad_watched_false_caps_signal_at_zero():
    graph = build_diary_taste_graph(
        _profiles(), [_entry(stars=5.0, note="Loved it", glad_watched=False)], "daniel"
    )
    assert graph["traits"]["warmth"]["affinity"] == 0.0


def test_two_entries_learn_a_trait_one_is_provisional():
    one = build_diary_taste_graph(_profiles(), [_entry()], "daniel")
    assert one["traits"]["warmth"]["status"] == "provisional"
    two = build_diary_taste_graph(
        _profiles(),
        [_entry(film="title:a:2020"), _entry(film="title:b:2021")],
        "daniel",
    )
    assert two["traits"]["warmth"]["status"] == "learned"
    assert two["traits"]["warmth"]["affinity"] > 0
    assert two["traits"]["nostalgia"]["status"] == "provisional"


def test_graphs_are_per_person_and_never_merged():
    entries = [
        _entry(person="daniel", film="title:a:2020", stars=5.0),
        _entry(person="keller", film="title:b:2021", stars=1.0, note="Hated it."),
    ]
    daniel = build_diary_taste_graph(_profiles(), entries, "daniel")
    keller = build_diary_taste_graph(_profiles(), entries, "keller")
    assert daniel["person"] == "daniel"
    assert daniel["diary_signal_count"] == 1
    assert keller["person"] == "keller"
    assert keller["diary_signal_count"] == 1
    assert daniel["traits"]["warmth"]["affinity"] > 0
    assert keller["traits"]["warmth"]["affinity"] < 0


def test_moment_mismatch_is_flagged_not_silently_learned():
    graph = build_diary_taste_graph(
        _profiles(),
        [_entry(fit_the_moment=False), _entry(film="title:b:2021")],
        "daniel",
    )
    assert graph["moment_mismatch_film_keys"] == ["title:a:2020"]
    assert graph["traits"]["warmth"]["status"] == "learned"


def test_diary_graph_file_round_trip_with_christmas_profiles(tmp_path: Path):
    repo = Path(__file__).resolve().parent.parent
    entries_path = tmp_path / "entries.json"
    entries_path.write_text(json.dumps([
        _entry(film="title:its-a-wonderful-life:1946", stars=5.0, note="Loved it."),
        _entry(film="title:die-hard:1988", stars=4.5, note="Great fun."),
    ]), encoding="utf-8")
    output = tmp_path / "graph.json"
    graph = build_diary_taste_graph_file(
        repo / "config" / "canonical_christmas_profiles_v1.json",
        entries_path,
        "daniel",
        output,
    )
    assert output.exists()
    assert graph["person"] == "daniel"
    assert graph["diary_signal_count"] == 2
    assert "christmas_cheer" in graph["traits"] or "warmth" in graph["traits"]
