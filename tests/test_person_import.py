import sqlite3
import subprocess
from pathlib import Path

import pytest

from cinema_brain.person_import import (
    assert_no_exports_staged,
    assert_path_outside_repo,
    export_files_tracked,
    import_person_export,
    person_db_path,
    person_summary,
    resolve_repo_root,
)


def _mini_export(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "ratings.csv").write_text(
        "Date,Name,Year,Letterboxd URI,Rating\n"
        "2026-11-01,The Thing,1982,https://boxd.it/test1,5\n"
        "2026-11-02,Die Hard,1988,https://boxd.it/test2,4\n",
        encoding="utf-8",
    )
    (directory / "watchlist.csv").write_text(
        "Date,Name,Year,Letterboxd URI\n"
        "2026-11-03,Arrival,2016,https://boxd.it/test3\n",
        encoding="utf-8",
    )


def test_import_builds_a_separate_person_database(tmp_path: Path):
    export_dir = tmp_path / "keller-export"
    _mini_export(export_dir)
    people_dir = tmp_path / "people"
    summary = import_person_export(export_dir, "Keller", people_dir=people_dir)
    assert summary["person"] == "Keller"
    assert summary["person_slug"] == "keller"
    db_path = Path(summary["db_path"])
    assert db_path == people_dir / "keller" / "cinema_brain.db"
    assert db_path.exists()
    person = person_summary(db_path)
    assert person["watched_count"] == 2
    assert person["rated_count"] == 2
    assert person["watchlist_count"] == 1
    assert person["top_rated"][0]["name"] == "The Thing"


def test_two_people_get_separate_databases(tmp_path: Path):
    export_dir = tmp_path / "export"
    _mini_export(export_dir)
    people_dir = tmp_path / "people"
    daniel = import_person_export(export_dir, "Daniel", people_dir=people_dir)
    keller = import_person_export(export_dir, "Keller", people_dir=people_dir)
    assert Path(daniel["db_path"]) != Path(keller["db_path"])
    assert person_summary(Path(daniel["db_path"]))["watched_count"] == 2
    assert person_summary(Path(keller["db_path"]))["watched_count"] == 2


def test_import_refuses_export_inside_the_repo(tmp_path: Path):
    repo_root = resolve_repo_root()
    inside = repo_root / "data" / "raw" / "someone"
    with pytest.raises(ValueError, match="inside the repository"):
        import_person_export(inside, "Keller", people_dir=tmp_path / "people")
    with pytest.raises(ValueError, match="inside the repository"):
        assert_path_outside_repo(inside, repo_root)


def test_import_refuses_people_dir_inside_the_repo(tmp_path: Path):
    export_dir = tmp_path / "export"
    _mini_export(export_dir)
    repo_root = resolve_repo_root()
    with pytest.raises(ValueError, match="inside the repository"):
        import_person_export(
            export_dir, "Keller", people_dir=repo_root / "people"
        )


def test_person_slug_must_be_sane():
    with pytest.raises(ValueError, match="at least one letter or digit"):
        person_db_path(Path("/tmp/people"), "!!!")
    assert person_db_path(Path("/tmp/people"), "Keller Davis").name == "cinema_brain.db"
    assert str(person_db_path(Path("/tmp/people"), "Keller Davis")).endswith(
        "keller-davis/cinema_brain.db"
    )


def test_export_files_tracked_detects_tracked_exports(tmp_path: Path):
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True
    )
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.name", "Test"], check=True
    )
    raw = repo / "data" / "raw" / "Letterboxd - Keller"
    raw.mkdir(parents=True)
    (raw / "diary.csv").write_text("Date,Name\n2026-01-01,Test\n", encoding="utf-8")
    (repo / "README.md").write_text("hi\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "add export"], check=True)
    tracked = export_files_tracked(repo)
    assert tracked == ["data/raw/Letterboxd - Keller/diary.csv"]


def test_assert_no_exports_staged_refuses_staged_exports(tmp_path: Path):
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True
    )
    subprocess.run(
        ["git", "-C", str(repo), "config", "user.name", "Test"], check=True
    )
    (repo / "README.md").write_text("hi\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "init"], check=True)
    raw = repo / "data" / "raw"
    raw.mkdir(parents=True)
    (raw / "diary.csv").write_text("Date,Name\n2026-01-01,Test\n", encoding="utf-8")
    assert_no_exports_staged(repo)
    subprocess.run(["git", "-C", str(repo), "add", "data/raw/diary.csv"], check=True)
    with pytest.raises(ValueError, match="staged for commit"):
        assert_no_exports_staged(repo)


def test_person_summary_missing_database(tmp_path: Path):
    with pytest.raises(ValueError, match="does not exist"):
        person_summary(tmp_path / "nobody" / "cinema_brain.db")


def test_import_missing_export_directory(tmp_path: Path):
    with pytest.raises(ValueError, match="does not exist"):
        import_person_export(
            tmp_path / "nope", "Keller", people_dir=tmp_path / "people"
        )
