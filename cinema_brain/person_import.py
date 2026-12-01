"""Per-person Letterboxd export import.

If a person drops in their own Letterboxd export (ratings, diary, watchlist),
the engine builds that person a separate database and a separate taste graph
and recommendation feed, never merged with anyone else's graph. The diary-only
bootstrap in ``diary_signals`` stays for people without an export.

Ingest stays local by construction:
- The source export directory must live OUTSIDE the repository. Import refuses
  any ``data_dir`` inside the repo worktree.
- The per-person database is written OUTSIDE the repository by default
  (``~/.cinema-brain/people/<person>/cinema_brain.db``). A caller-supplied
  people directory inside the repo is refused too.
- ``export_files_tracked`` and ``assert_no_exports_staged`` expose the
  privacy guard: they detect Letterboxd export files tracked or staged in the
  repo, so a commit can never quietly include them.
"""
from __future__ import annotations

import json
import re
import subprocess
import unicodedata
from pathlib import Path
from typing import Any

from .ingest import ingest

DEFAULT_PEOPLE_DIR_NAME = ".cinema-brain"
EXPORT_GLOB = "data/raw/**"


def _person_slug(person: str) -> str:
    value = unicodedata.normalize("NFKD", person).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    if not slug:
        raise ValueError("person name must contain at least one letter or digit")
    return slug


def resolve_repo_root(start: Path | None = None) -> Path:
    """Return the git worktree root, falling back to this package's repo root."""
    start = start or Path(__file__).resolve().parent.parent
    try:
        result = subprocess.run(
            ["git", "-C", str(start), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
        )
        return Path(result.stdout.strip())
    except (subprocess.SubprocessError, OSError, ValueError):
        return Path(__file__).resolve().parent.parent


def _is_inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def assert_path_outside_repo(path: Path, repo_root: Path) -> None:
    if _is_inside(path, repo_root):
        raise ValueError(
            f"refusing path inside the repository: {path} "
            "(Letterboxd exports must stay local and are never committed)"
        )


def person_db_path(people_dir: Path, person: str) -> Path:
    return people_dir / _person_slug(person) / "cinema_brain.db"


def import_person_export(
    data_dir: Path,
    person: str,
    *,
    people_dir: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Ingest one person's Letterboxd export into their own local database.

    Returns the ingest summary plus the person and database path. Raises
    ``ValueError`` when the export or the destination sits inside the repo.
    """
    root = resolve_repo_root(repo_root)
    source = Path(data_dir)
    assert_path_outside_repo(source, root)
    if not source.is_dir():
        raise ValueError(f"export directory does not exist: {source}")

    destination_root = people_dir or (Path.home() / DEFAULT_PEOPLE_DIR_NAME / "people")
    assert_path_outside_repo(destination_root, root)
    db_path = person_db_path(destination_root, person)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    summary = ingest(source, db_path)
    return {
        "person": person,
        "person_slug": _person_slug(person),
        "db_path": str(db_path),
        "export_dir": str(source.resolve()),
        **summary,
    }


def export_files_tracked(repo_root: Path | None = None) -> list[str]:
    """List Letterboxd export files tracked in the repo (the privacy flag)."""
    root = resolve_repo_root(repo_root)
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--", EXPORT_GLOB],
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
        )
    except (subprocess.SubprocessError, OSError):
        return []
    return [line for line in result.stdout.splitlines() if line.strip()]


def assert_no_exports_staged(repo_root: Path | None = None) -> None:
    """Refuse when a Letterboxd export file is staged for commit."""
    root = resolve_repo_root(repo_root)
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "diff", "--cached", "--name-only", "--", EXPORT_GLOB],
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
        )
    except (subprocess.SubprocessError, OSError):
        return
    staged = [line for line in result.stdout.splitlines() if line.strip()]
    if staged:
        raise ValueError(
            "refusing to proceed: Letterboxd export files are staged for commit "
            f"and must stay local: {', '.join(staged)}"
        )


def person_summary(db_path: Path) -> dict[str, Any]:
    """Summarize one person's local database without touching anyone else's."""
    import sqlite3

    db_path = Path(db_path)
    if not db_path.exists():
        raise ValueError(f"person database does not exist: {db_path}")
    with sqlite3.connect(db_path) as conn:
        watched = conn.execute("SELECT COUNT(*) FROM films WHERE watched=1").fetchone()[0]
        rated = conn.execute(
            "SELECT COUNT(*) FROM films WHERE watched=1 AND rating IS NOT NULL"
        ).fetchone()[0]
        watchlist = conn.execute(
            "SELECT COUNT(*) FROM films WHERE watchlist=1 AND watched=0"
        ).fetchone()[0]
        top = conn.execute(
            "SELECT name, year, rating FROM films WHERE watched=1 AND rating IS NOT NULL "
            "ORDER BY rating DESC, name ASC LIMIT 5"
        ).fetchall()
    return {
        "db_path": str(db_path),
        "watched_count": watched,
        "rated_count": rated,
        "watchlist_count": watchlist,
        "top_rated": [
            {"name": name, "year": year, "rating": rating} for name, year, rating in top
        ],
    }


def write_person_summary(db_path: Path, output_path: Path) -> dict[str, Any]:
    summary = person_summary(db_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary
