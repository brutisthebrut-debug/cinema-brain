import json
from pathlib import Path

import pytest

from cinema_brain.canonical_profiles import (
    CanonicalProfileError,
    load_profiles,
    profile_report,
)
from cinema_brain.trait_registry import load_trait_registry


REGISTRY = Path("config/trait_registry_christmas_v1.json")
PROFILES = Path("config/canonical_christmas_profiles_v1.json")


def test_christmas_registry_validates():
    registry = load_trait_registry(REGISTRY)
    assert registry.version == "1.0.0"
    assert len(registry.traits) == 67
    assert registry.get("christmas_cheer").family == "seasonal_mood"
    assert registry.get("queer_joy").family == "romance"
    assert registry.get("warmth").family == "emotional_tone"


def test_christmas_profiles_validate_against_registry():
    profiles = load_profiles(PROFILES, REGISTRY)
    assert len(profiles) == 31
    assert all(profile.status == "candidate_review" for profile in profiles)
    assert all(profile.registry_version == "1.0.0" for profile in profiles)
    assert all(3 <= len(profile.assignments) <= 5 for profile in profiles)
    assert sum(len(profile.assignments) for profile in profiles) == 155


def test_christmas_profiles_cover_the_december_list():
    profiles = load_profiles(PROFILES, REGISTRY)
    titles = {profile.title for profile in profiles}
    assert "It's a Wonderful Life" in titles
    assert "Die Hard" in titles
    assert "Tokyo Godfathers" in titles
    assert "When Harry Met Sally..." in titles
    assert len({profile.film_key for profile in profiles}) == 31


def test_christmas_profile_report():
    report = profile_report(PROFILES, REGISTRY)
    assert report == {
        "valid": True,
        "profile_version": "1.0.0-candidate",
        "registry_version": "1.0.0",
        "film_count": 31,
        "reviewed_count": 0,
        "candidate_count": 31,
        "assignment_count": 155,
    }


def test_christmas_profiles_use_only_registry_traits():
    registry = load_trait_registry(REGISTRY)
    for profile in load_profiles(PROFILES, REGISTRY):
        for assignment in profile.assignments:
            assert registry.get(assignment.trait_id).trait_id == assignment.trait_id
            assert 0 <= assignment.value <= 1
            assert 0 <= assignment.confidence <= 1
            assert assignment.source == "human_authored"
            assert assignment.rationale.strip()
