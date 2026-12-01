import sqlite3
from pathlib import Path

from cinema_brain.learning import (
    fetch_learning_record,
    freeze_recommendation,
    record_outcome,
    record_trait_evidence,
    recommendation_trust,
)
from cinema_brain.schema import SCHEMA_SQL


def setup_db(path: Path) -> None:
    with sqlite3.connect(path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.execute(
            "INSERT INTO films(film_key,name,year,watched) VALUES(?,?,?,?)",
            ("title:vicious:2025", "Vicious", 2025, 0),
        )
        conn.execute(
            "INSERT INTO films(film_key,name,year,watched) VALUES(?,?,?,?)",
            ("title:undertone:2025", "Undertone", 2025, 1),
        )


def test_learning_ledger_freezes_prediction_and_records_error(tmp_path):
    db = tmp_path / "brain.db"
    setup_db(db)

    record_trait_evidence(
        db,
        film_key="title:undertone:2025",
        trait_id="creeping_dread",
        polarity=1.0,
        strength=4.0,
        confidence=0.95,
        source_type="chat_reaction",
        source_ref="2026-08-02-undertone",
        evidence_text="Scared me like The Blair Witch.",
        model_version="taste-0.1.0",
    )

    run_id = freeze_recommendation(
        db,
        run_id="charlotte-vicious-test",
        request={"mood": ["creepy"], "services": ["paramount_plus"]},
        model_version="recommend-0.1.0",
        candidates=[{
            "film_key": "title:vicious:2025",
            "score": 3.8,
            "accepted": True,
            "score_components": {"mood_fit": 0.8, "trait_fit": 0.7},
        }],
        selected_film_key="title:vicious:2025",
        predicted_score=3.8,
        confidence=0.72,
        explanation={"why": ["creeping dread", "isolation"]},
        availability={"service": "paramount_plus", "verified": "2026-08-02"},
    )

    error = record_outcome(
        db,
        run_id=run_id,
        film_key="title:vicious:2025",
        actual_rating=4.0,
        reaction_text="Strong atmosphere and sustained unease.",
        started=True,
        completed=True,
        scared=True,
    )
    assert error == 0.2

    record = fetch_learning_record(db, run_id)
    assert record["request"]["services"] == ["paramount_plus"]
    assert record["candidates"][0]["score_components"]["mood_fit"] == 0.8
    assert record["outcome"]["actual_rating"] == 4.0
    assert record["outcome"]["prediction_error"] == 0.2


def test_outcome_cannot_be_attached_to_different_film(tmp_path):
    db = tmp_path / "brain.db"
    setup_db(db)
    run_id = freeze_recommendation(
        db,
        request={},
        model_version="recommend-0.1.0",
        candidates=[{"film_key": "title:vicious:2025", "score": 3.0}],
        selected_film_key="title:vicious:2025",
        predicted_score=3.0,
        confidence=0.5,
        explanation={},
        availability={},
    )

    try:
        record_outcome(
            db,
            run_id=run_id,
            film_key="title:undertone:2025",
            actual_rating=4.0,
            reaction_text=None,
        )
    except ValueError as exc:
        assert "does not match" in str(exc)
    else:
        raise AssertionError("mismatched outcome should fail")

def _freeze(db, run_id, film="title:vicious:2025", predicted=3.8):
    return freeze_recommendation(
        db,
        run_id=run_id,
        request={},
        model_version="recommend-0.1.0",
        candidates=[{"film_key": film, "score": predicted}],
        selected_film_key=film,
        predicted_score=predicted,
        confidence=0.5,
        explanation={},
        availability={},
    )


def test_outcome_records_glad_watched_and_fit_the_moment(tmp_path):
    db = tmp_path / "brain.db"
    setup_db(db)
    run_id = _freeze(db, "trust-run-1")
    record_outcome(
        db,
        run_id=run_id,
        film_key="title:vicious:2025",
        actual_rating=4.5,
        reaction_text="Loved it.",
        started=True,
        completed=True,
        glad_watched=True,
        fit_the_moment=True,
    )
    record = fetch_learning_record(db, run_id)
    assert record["outcome"]["glad_watched"] == 1
    assert record["outcome"]["fit_the_moment"] == 1
    assert record["outcome"]["completed"] == 1


def test_outcome_booleans_default_to_null_when_unset(tmp_path):
    db = tmp_path / "brain.db"
    setup_db(db)
    run_id = _freeze(db, "trust-run-2")
    record_outcome(
        db,
        run_id=run_id,
        film_key="title:vicious:2025",
        actual_rating=3.0,
        reaction_text=None,
    )
    record = fetch_learning_record(db, run_id)
    assert record["outcome"]["glad_watched"] is None
    assert record["outcome"]["fit_the_moment"] is None


def test_outcome_booleans_update_on_rerecord(tmp_path):
    db = tmp_path / "brain.db"
    setup_db(db)
    run_id = _freeze(db, "trust-run-3")
    record_outcome(
        db, run_id=run_id, film_key="title:vicious:2025",
        actual_rating=2.0, reaction_text="Not for me.",
        completed=False, glad_watched=False, fit_the_moment=False,
    )
    record_outcome(
        db, run_id=run_id, film_key="title:vicious:2025",
        actual_rating=4.0, reaction_text="Grew on me.",
        completed=True, glad_watched=True, fit_the_moment=True,
    )
    record = fetch_learning_record(db, run_id)
    assert record["outcome"]["glad_watched"] == 1
    assert record["outcome"]["fit_the_moment"] == 1
    assert record["outcome"]["actual_rating"] == 4.0


def test_recommendation_trust_aggregates_outcomes(tmp_path):
    db = tmp_path / "brain.db"
    setup_db(db)
    for index, (glad, completed, fit, rating) in enumerate([
        (True, True, True, 4.5),
        (True, True, None, 4.0),
        (False, False, False, 2.0),
        (True, True, True, 5.0),
    ]):
        run_id = _freeze(db, f"trust-run-{index}", predicted=3.5)
        record_outcome(
            db, run_id=run_id, film_key="title:vicious:2025",
            actual_rating=rating, reaction_text=None,
            completed=completed, glad_watched=glad, fit_the_moment=fit,
        )
    trust = recommendation_trust(db)
    assert trust["outcome_count"] == 4
    assert trust["glad_watched_count"] == 3
    assert trust["recommendation_trust"] == 0.75
    assert trust["completion_rate"] == 0.75
    assert trust["moment_fit_rate"] == round(2 / 3, 6)
    assert trust["mean_absolute_prediction_error"] == round(
        (1.0 + 0.5 + 1.5 + 1.5) / 4, 6
    )


def test_recommendation_trust_empty_database(tmp_path):
    db = tmp_path / "empty.db"
    trust = recommendation_trust(db)
    assert trust["outcome_count"] == 0
    assert trust["recommendation_trust"] is None
    assert trust["completion_rate"] is None
    assert trust["moment_fit_rate"] is None
    assert trust["mean_absolute_prediction_error"] is None


def test_ensure_schema_migrates_old_outcomes_table(tmp_path):
    # Simulate a database created before the new columns existed.
    db = tmp_path / "old.db"
    with sqlite3.connect(db) as conn:
        conn.executescript(SCHEMA_SQL.replace(
            "    glad_watched INTEGER,\n    fit_the_moment INTEGER,\n", ""
        ))
        conn.execute(
            "INSERT INTO films(film_key,name,year,watched) VALUES(?,?,?,?)",
            ("title:vicious:2025", "Vicious", 2025, 0),
        )
    run_id = _freeze(db, "trust-run-old")
    record_outcome(
        db, run_id=run_id, film_key="title:vicious:2025",
        actual_rating=4.0, reaction_text=None,
        completed=True, glad_watched=True, fit_the_moment=False,
    )
    record = fetch_learning_record(db, run_id)
    assert record["outcome"]["glad_watched"] == 1
    assert record["outcome"]["fit_the_moment"] == 0
