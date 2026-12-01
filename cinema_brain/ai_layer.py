"""Optional AI layer for cinema-brain.

Design rules:

- Local heuristics first. Everything works with no key, no network, and no
  spending. ``infer_traits_from_text`` defaults to the local phrase-matching
  heuristic that :func:`cinema_brain.taste.infer_traits` already uses.
- Any external provider sits behind an explicit opt-in flag plus environment
  variables (``CINEMA_BRAIN_AI_API_KEY``, ``CINEMA_BRAIN_AI_BASE_URL``,
  ``CINEMA_BRAIN_AI_MODEL``). It is never required and never sends anything
  unless the caller opts in.
- Explanations are generated from the scored film's own match/mismatch
  components, so they stay grounded in the taste graph instead of inventing
  reasons.
- Semantic matching is trait-vector cosine similarity over canonical
  profiles: no embeddings, no external service, fully offline.
"""

from __future__ import annotations

import json
import math
import os
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Protocol

from .taste import infer_traits


class AIProviderError(Exception):
    """Raised when an optional AI provider fails (bad response, bad key, ...)."""


class TraitInferer(Protocol):
    """Anything that maps free text to trait scores.

    ``taxonomy`` is the alias-map document :func:`cinema_brain.taste.infer_traits`
    expects: ``{"aliases": {phrase: [trait_id, ...]}}``. The local heuristic
    returns raw match counts times a sentiment multiplier, so scores can
    exceed 1 or go negative when a trait is contradicted; external providers
    return scores in 0..1.
    """

    def infer(self, text: str, taxonomy: dict[str, Any]) -> dict[str, float]: ...


@dataclass
class LocalHeuristicProvider:
    """Offline trait inference reusing the taste module's phrase matching."""

    def infer(self, text: str, taxonomy: dict[str, Any]) -> dict[str, float]:
        return infer_traits(text, taxonomy)


@dataclass
class OpenAICompatibleProvider:
    """Minimal OpenAI-compatible chat-completions provider.

    The ``requester`` callable exists so tests can inject a fake HTTP layer;
    production uses :func:`urllib.request.urlopen` directly.
    """

    api_key: str
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    requester: Callable[..., Any] | None = None

    def _request(self, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url.rstrip('/')}/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        opener = self.requester or urllib.request.urlopen
        try:
            response = opener(request)
            raw = response.read() if hasattr(response, "read") else response
        except Exception as error:  # pragma: no cover - network failure path
            raise AIProviderError(f"AI provider request failed: {error}") from error
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        try:
            return json.loads(raw)
        except json.JSONDecodeError as error:
            raise AIProviderError("AI provider returned non-JSON") from error

    def infer(self, text: str, taxonomy: dict[str, Any]) -> dict[str, float]:
        aliases = taxonomy.get("aliases", {}) or {}
        traits = sorted({trait for mapped in aliases.values() for trait in mapped})
        payload = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Score the text for each trait on a 0-1 scale. "
                        "Reply with JSON only: an object mapping trait id to a number. "
                        "Use 0 for traits that are absent or contradicted."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {"text": text, "traits": traits}, ensure_ascii=False
                    ),
                },
            ],
        }
        data = self._request(payload)
        try:
            content = data["choices"][0]["message"]["content"]
            parsed = json.loads(content)
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
            raise AIProviderError("AI provider returned an unusable response") from error
        if not isinstance(parsed, dict):
            raise AIProviderError("AI provider did not return a trait object")
        result: dict[str, float] = {}
        known = set(traits)
        for trait_id, value in parsed.items():
            if trait_id not in known:
                continue
            try:
                score = float(value)
            except (TypeError, ValueError):
                continue
            result[trait_id] = min(1.0, max(0.0, score))
        return result


def get_ai_provider(*, opt_in: bool = False) -> TraitInferer:
    """Return the AI provider for this run.

    Without ``opt_in`` this always returns the local heuristic provider.
    With ``opt_in``, it returns an OpenAI-compatible provider configured from
    environment variables, and raises :class:`ValueError` if no API key is set.
    """
    if not opt_in:
        return LocalHeuristicProvider()
    api_key = os.getenv("CINEMA_BRAIN_AI_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "CINEMA_BRAIN_AI_API_KEY is required when the AI provider is opted in"
        )
    return OpenAICompatibleProvider(
        api_key=api_key,
        base_url=os.getenv(
            "CINEMA_BRAIN_AI_BASE_URL", "https://api.openai.com/v1"
        ).strip(),
        model=os.getenv("CINEMA_BRAIN_AI_MODEL", "gpt-4o-mini").strip(),
    )


def infer_traits_from_text(
    text: str,
    taxonomy: dict[str, Any],
    *,
    opt_in: bool = False,
    provider: TraitInferer | None = None,
) -> dict[str, float]:
    """Infer trait scores from free text.

    Local heuristics by default. Pass ``opt_in=True`` (and set
    ``CINEMA_BRAIN_AI_API_KEY``) to use an external provider, or pass an
    explicit ``provider`` instance.
    """
    chosen = provider or get_ai_provider(opt_in=opt_in)
    return chosen.infer(text, taxonomy)


def explain_recommendation(scored_film: dict[str, Any]) -> dict[str, Any]:
    """Build a plain-language explanation for one scored film.

    Grounded in the film's own top matches and mismatches from the taste
    graph: nothing here is invented, it only narrates what the scorer found.
    """
    title = scored_film.get("title", "this film")
    year = scored_film.get("year")
    label = f"{title} ({year})" if year else title
    score = float(scored_film.get("taste_score", 0.0))
    confidence = float(scored_film.get("confidence", 0.0))

    matches = scored_film.get("top_matches", []) or []
    mismatches = scored_film.get("top_mismatches", []) or []

    reasons = [
        f"leans into {item['trait_id']}, which you rate highly"
        for item in matches
    ]
    cautions = [
        f"has {item['trait_id']}, which you have rated down before"
        for item in mismatches
    ]

    parts = [f"{label} scored {score:.2f} (confidence {confidence:.2f})."]
    if reasons:
        parts.append(
            "It is recommended because it " + "; ".join(reasons) + "."
        )
    else:
        parts.append("No single trait drove the score; it fits your taste overall.")
    if cautions:
        parts.append("Heads up: it " + "; ".join(cautions) + ".")
    if scored_film.get("cold_start"):
        parts.append(
            "This one is a cold-start pick: there was not enough taste evidence, "
            "so it is ranked by your watchlist score instead."
        )
    return {
        "title": title,
        "text": " ".join(parts),
        "reasons": reasons,
        "cautions": cautions,
    }


def film_trait_vector(profile: dict[str, Any]) -> dict[str, float]:
    """Trait vector for one canonical profile: value * confidence per trait."""
    vector: dict[str, float] = {}
    for assignment in profile.get("traits", []):
        trait_id = assignment.get("trait_id")
        if not trait_id:
            continue
        vector[trait_id] = float(assignment.get("value", 0.0)) * float(
            assignment.get("confidence", 1.0)
        )
    return vector


def cosine_similarity(left: dict[str, float], right: dict[str, float]) -> float:
    """Cosine similarity between two trait vectors (0 when either is empty)."""
    if not left or not right:
        return 0.0
    shared = set(left) & set(right)
    dot = sum(left[trait] * right[trait] for trait in shared)
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return dot / (left_norm * right_norm)


def find_similar_films(
    film_key: str,
    profiles: dict[str, Any],
    *,
    top_n: int = 5,
) -> list[dict[str, Any]]:
    """Find the most similar films to ``film_key`` by trait-vector cosine.

    ``profiles`` is a corpus document with a ``films`` list (the same shape
    as the canonical profile files). The target film itself is excluded.
    """
    films = profiles.get("films", [])
    target = next(
        (film for film in films if film.get("film_key") == film_key), None
    )
    if target is None:
        raise ValueError(f"unknown film_key: {film_key}")
    target_vector = film_trait_vector(target)

    ranked: list[dict[str, Any]] = []
    for film in films:
        if film.get("film_key") == film_key:
            continue
        vector = film_trait_vector(film)
        shared = sorted(set(target_vector) & set(vector))
        ranked.append({
            "film_key": film.get("film_key"),
            "title": film.get("title"),
            "year": film.get("year"),
            "similarity": round(cosine_similarity(target_vector, vector), 6),
            "shared_traits": shared,
        })
    ranked.sort(
        key=lambda item: (item["similarity"], item["title"] or ""),
        reverse=True,
    )
    return ranked[: max(0, top_n)]
