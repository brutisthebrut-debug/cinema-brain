import json
from pathlib import Path

from cinema_brain.trait_registry import load_trait_registry


REGISTRY = Path("config/trait_registry_general_v1.json")
CORPUS = Path("config/general_recommendation_corpus_v1.json")
GOLDEN = Path("config/golden_general_v1.json")
TV_CORPUS = Path("config/tv_candidate_corpus_v1.json")


def test_general_registry_validates_and_covers_genres():
    registry = load_trait_registry(REGISTRY)
    assert registry.version == "1.0.0"
    assert len(registry.traits) == 94
    families = {trait.family for trait in registry.traits}
    for family in (
        "drama", "comedy", "romance", "thriller", "sci-fi",
        "animation", "documentary", "action", "mystery",
        "seasonal_mood", "family_theme", "spectacle",
    ):
        assert family in families


def test_general_corpus_uses_only_registry_traits():
    registry = load_trait_registry(REGISTRY)
    known = {trait.trait_id for trait in registry.traits}
    raw = json.loads(CORPUS.read_text(encoding="utf-8"))
    assert raw["registry_version"] == "1.0.0"
    assert len(raw["films"]) == 20
    for film in raw["films"]:
        assert 3 <= len(film["traits"]) <= 5
        for assignment in film["traits"]:
            assert assignment["trait_id"] in known
            assert 0 <= assignment["value"] <= 1
            assert 0 <= assignment["confidence"] <= 1
            assert assignment["rationale"].strip()
    assert len({film["film_key"] for film in raw["films"]}) == 20


def test_general_corpus_spans_genres():
    raw = json.loads(CORPUS.read_text(encoding="utf-8"))
    titles = {film["title"] for film in raw["films"]}
    for title in (
        "The Shawshank Redemption", "Parasite", "Before Sunrise", "Se7en",
        "Blade Runner", "Spirited Away", "Free Solo", "The Godfather",
    ):
        assert title in titles


def test_golden_general_set_is_seed_only():
    raw = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert raw["status"] == "seed"
    assert len(raw["records"]) == 10
    for record in raw["records"]:
        assert record["reviewed"] is False
        assert record["expected_traits"]
        assert record["entity_type"] == "film"


def test_tv_corpus_uses_only_registry_traits():
    registry = load_trait_registry(REGISTRY)
    known = {trait.trait_id for trait in registry.traits}
    raw = json.loads(TV_CORPUS.read_text(encoding="utf-8"))
    assert len(raw["series"]) == 18
    for series in raw["series"]:
        assert series["series_key"].startswith("tv:")
        assert series["creators"]
        assert series["genres"]
        assert 2 <= len(series["themes"]) <= 4
        for theme in series["themes"]:
            assert theme in known
    assert len({s["series_key"] for s in raw["series"]}) == 18
