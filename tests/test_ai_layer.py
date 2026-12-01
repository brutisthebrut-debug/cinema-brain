import json
import os

import pytest

from cinema_brain.ai_layer import (
    AIProviderError,
    LocalHeuristicProvider,
    OpenAICompatibleProvider,
    cosine_similarity,
    explain_recommendation,
    film_trait_vector,
    find_similar_films,
    get_ai_provider,
    infer_traits_from_text,
)


TAXONOMY = {
    "aliases": {
        "dread": ["creeping_dread"],
        "isolation": ["isolation"],
        "creepy kids": ["creepy_kids"],
        "warm and cozy": ["warmth"],
    }
}


def test_local_inference_uses_phrase_matching():
    result = infer_traits_from_text(
        "loved the dread and the isolation, so creepy", TAXONOMY
    )
    assert result["creeping_dread"] > 0
    assert result["isolation"] > 0
    assert "warmth" not in result


def test_local_inference_is_positive_word_boosted():
    plain = LocalHeuristicProvider().infer("dread", TAXONOMY)
    boosted = LocalHeuristicProvider().infer("loved the dread", TAXONOMY)
    assert boosted["creeping_dread"] > plain["creeping_dread"]


def test_local_inference_negative_sentiment_flips_sign():
    result = infer_traits_from_text(
        "dread dread dread, hated it, awful", TAXONOMY
    )
    assert result["creeping_dread"] < 0


def test_provider_defaults_to_local_without_opt_in(monkeypatch):
    monkeypatch.delenv("CINEMA_BRAIN_AI_API_KEY", raising=False)
    assert isinstance(get_ai_provider(), LocalHeuristicProvider)
    assert isinstance(get_ai_provider(opt_in=False), LocalHeuristicProvider)


def test_opt_in_without_key_raises(monkeypatch):
    monkeypatch.delenv("CINEMA_BRAIN_AI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="CINEMA_BRAIN_AI_API_KEY"):
        get_ai_provider(opt_in=True)


def test_opt_in_with_key_builds_openai_provider(monkeypatch):
    monkeypatch.setenv("CINEMA_BRAIN_AI_API_KEY", "test-key")
    monkeypatch.setenv("CINEMA_BRAIN_AI_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("CINEMA_BRAIN_AI_MODEL", "test-model")
    provider = get_ai_provider(opt_in=True)
    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.model == "test-model"
    assert provider.base_url == "https://example.invalid/v1"


def _fake_opener(payload):
    class FakeResponse:
        def read(self):
            return json.dumps(payload).encode("utf-8")

    def opener(request):
        return FakeResponse()

    return opener


def test_openai_provider_parses_trait_scores():
    payload = {
        "choices": [
            {"message": {"content": json.dumps({"creeping_dread": 0.9, "warmth": 0.1, "bogus": 1.0})}}
        ]
    }
    provider = OpenAICompatibleProvider(
        api_key="test-key", requester=_fake_opener(payload)
    )
    result = provider.infer("some review", TAXONOMY)
    assert result == {"creeping_dread": 0.9, "warmth": 0.1}


def test_openai_provider_rejects_unusable_response():
    provider = OpenAICompatibleProvider(
        api_key="test-key", requester=_fake_opener({"choices": []})
    )
    with pytest.raises(AIProviderError):
        provider.infer("some review", TAXONOMY)


def test_explain_recommendation_narrates_matches_and_mismatches():
    scored = {
        "title": "The Thing",
        "year": 1982,
        "taste_score": 0.82,
        "confidence": 0.71,
        "top_matches": [{"trait_id": "creeping_dread", "contribution": 0.4}],
        "top_mismatches": [{"trait_id": "warmth", "contribution": -0.3}],
    }
    explanation = explain_recommendation(scored)
    assert "The Thing (1982)" in explanation["text"]
    assert "creeping_dread" in explanation["text"]
    assert "warmth" in explanation["text"]
    assert explanation["reasons"]
    assert explanation["cautions"]


def test_explain_recommendation_handles_no_evidence():
    explanation = explain_recommendation(
        {"title": "Unknown", "taste_score": 0.0, "confidence": 0.0}
    )
    assert "Unknown" in explanation["text"]
    assert explanation["reasons"] == []
    assert explanation["cautions"] == []


def test_explain_recommendation_flags_cold_start():
    explanation = explain_recommendation(
        {"title": "Cold", "taste_score": 0.0, "confidence": 0.0, "cold_start": True}
    )
    assert "cold-start" in explanation["text"]


def test_cosine_similarity_basics():
    assert cosine_similarity({"a": 1.0}, {"a": 1.0}) == pytest.approx(1.0)
    assert cosine_similarity({"a": 1.0}, {"b": 1.0}) == pytest.approx(0.0)
    assert cosine_similarity({}, {"a": 1.0}) == pytest.approx(0.0)
    assert cosine_similarity({"a": 1.0, "b": 1.0}, {"a": 1.0}) == pytest.approx(
        0.707107, abs=1e-5
    )


def test_film_trait_vector_weights_by_confidence():
    profile = {
        "traits": [
            {"trait_id": "dread", "value": 0.9, "confidence": 0.5},
            {"trait_id": "warmth", "value": 1.0, "confidence": 1.0},
        ]
    }
    assert film_trait_vector(profile) == {"dread": 0.45, "warmth": 1.0}


def _profiles():
    return {
        "films": [
            {
                "film_key": "film:a",
                "title": "A",
                "year": 1980,
                "traits": [
                    {"trait_id": "dread", "value": 1.0, "confidence": 1.0},
                    {"trait_id": "isolation", "value": 1.0, "confidence": 1.0},
                ],
            },
            {
                "film_key": "film:b",
                "title": "B",
                "year": 1981,
                "traits": [
                    {"trait_id": "dread", "value": 1.0, "confidence": 1.0},
                    {"trait_id": "isolation", "value": 0.9, "confidence": 1.0},
                ],
            },
            {
                "film_key": "film:c",
                "title": "C",
                "year": 1982,
                "traits": [
                    {"trait_id": "warmth", "value": 1.0, "confidence": 1.0},
                ],
            },
        ]
    }


def test_find_similar_films_ranks_by_trait_overlap():
    similar = find_similar_films("film:a", _profiles(), top_n=2)
    assert [item["film_key"] for item in similar] == ["film:b", "film:c"]
    assert similar[0]["similarity"] == pytest.approx(0.9986, abs=1e-3)
    assert similar[0]["shared_traits"] == ["dread", "isolation"]
    assert similar[1]["similarity"] == pytest.approx(0.0)


def test_find_similar_films_rejects_unknown_key():
    with pytest.raises(ValueError, match="unknown film_key"):
        find_similar_films("film:nope", _profiles())
