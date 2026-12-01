from cinema_brain.candidate_recommendation_ranking import rank_eligible_candidates
from cinema_brain.canonical_taste_scoring import score_canonical_films
from cinema_brain.diversity_aware_ranking import build_diverse_slate


def _graph():
    return {
        "model_version": "test-graph",
        "traits": {
            "warmth": {"affinity": 0.9, "confidence": 0.9, "status": "learned"},
            "nostalgia": {"affinity": 0.8, "confidence": 0.8, "status": "learned"},
            "mystery": {"affinity": 0.7, "confidence": 0.5, "status": "provisional"},
        },
    }


def _corpus():
    def trait(trait_id, value=0.9):
        return {"trait_id": trait_id, "value": value, "confidence": 0.9, "rationale": "test"}

    return {
        "version": "test-corpus",
        "registry_version": "test-registry",
        "films": [
            {
                "film_key": "title:learned-film:2020",
                "title": "Learned Film",
                "year": 2020,
                "traits": [trait("warmth"), trait("nostalgia")],
            },
            {
                "film_key": "title:provisional-film:2021",
                "title": "Provisional Film",
                "year": 2021,
                "traits": [trait("mystery"), trait("mystery")],
            },
            {
                "film_key": "title:mixed-film:2022",
                "title": "Mixed Film",
                "year": 2022,
                "traits": [trait("warmth"), trait("mystery")],
            },
        ],
    }


def test_scoring_reports_provisional_trait_count():
    result = score_canonical_films(_corpus(), _graph())
    by_title = {film["title"]: film for film in result["films"]}
    assert by_title["Learned Film"]["provisional_trait_count"] == 0
    assert by_title["Provisional Film"]["provisional_trait_count"] == 2
    assert by_title["Mixed Film"]["provisional_trait_count"] == 1


def test_provisional_only_film_abstains_by_default():
    result = rank_eligible_candidates(_corpus(), _graph())
    titles = [film["title"] for film in result["recommendations"]]
    assert "Provisional Film" not in titles
    abstained = next(
        film for film in result["abstentions"] if film["title"] == "Provisional Film"
    )
    assert "provisional_evidence_only" in abstained["abstention_reasons"]
    assert "Mixed Film" in titles


def test_provisional_rule_can_be_relaxed():
    result = rank_eligible_candidates(_corpus(), _graph(), require_learned_traits=False)
    titles = [film["title"] for film in result["recommendations"]]
    assert "Provisional Film" in titles


def test_cold_start_off_by_default():
    result = rank_eligible_candidates(
        _corpus(), _graph(), cold_start_scores={"title:provisional-film:2021": 9.5}
    )
    assert result["cold_start_count"] == 0
    assert result["cold_start_recommendations"] == []


def test_cold_start_surfaces_flagged_fallbacks_after_recommendations():
    result = rank_eligible_candidates(
        _corpus(),
        _graph(),
        include_cold_start=True,
        cold_start_scores={"title:provisional-film:2021": 9.5},
    )
    assert result["cold_start_count"] == 1
    cold = result["cold_start_recommendations"][0]
    assert cold["title"] == "Provisional Film"
    assert cold["decision"] == "cold_start"
    assert cold["cold_start"] is True
    assert cold["fallback_score"] == 9.5
    assert cold["recommendation_rank"] == len(result["recommendations"]) + 1
    assert "Provisional Film" not in [
        film["title"] for film in result["abstentions"]
    ]


def test_cold_start_needs_a_fallback_score():
    result = rank_eligible_candidates(_corpus(), _graph(), include_cold_start=True)
    assert result["cold_start_count"] == 0
    assert len(result["abstentions"]) == 1


def _film(key, title, score, confidence, traits):
    return {
        "film_key": key,
        "title": title,
        "taste_score": score,
        "confidence": confidence,
        "traits": [{"trait_id": trait} for trait in traits],
    }


def test_diversity_floor_prefers_novel_picks():
    ranking = {
        "recommendations": [
            _film("a", "A", 0.95, 0.8, ["warmth", "nostalgia"]),
            _film("b", "B", 0.93, 0.8, ["warmth", "nostalgia"]),
            _film("c", "C", 0.89, 0.7, ["mystery", "twist"]),
        ]
    }
    result = build_diverse_slate(ranking, slate_size=2, min_novelty=0.5)
    assert [item["film_key"] for item in result["slate"]] == ["a", "c"]
    assert result["min_novelty"] == 0.5
    assert result["slate_metrics"]["novelty_floor_skipped"] == 0


def test_diversity_floor_falls_back_and_counts_skips():
    ranking = {
        "recommendations": [
            _film("a", "A", 0.95, 0.8, ["warmth", "nostalgia"]),
            _film("b", "B", 0.93, 0.8, ["warmth", "nostalgia"]),
        ]
    }
    result = build_diverse_slate(ranking, slate_size=2, min_novelty=0.9)
    assert len(result["slate"]) == 2
    assert result["slate_metrics"]["novelty_floor_skipped"] == 1


def test_diversity_floor_validation():
    ranking = {"recommendations": []}
    try:
        build_diverse_slate(ranking, min_novelty=1.5)
    except ValueError as error:
        assert "min_novelty" in str(error)
    else:
        raise AssertionError("expected ValueError")
