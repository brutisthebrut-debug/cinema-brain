from __future__ import annotations

import gzip
import json
import re
import time
import zlib
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from dataclasses import dataclass

from .metadata import FilmLookup, FilmMetadata

ACTION_API = "https://www.wikidata.org/w/api.php"
USER_AGENT = "CinemaBrain/0.1 (private personal movie intelligence; contact via GitHub brutisthebrut-debug/cinema-brain)"
FILM_TYPES = {"Q11424", "Q202866", "Q24869", "Q29168811"}
TV_TYPES = {"Q5398426", "Q25705464"}


def _normalize_title(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _decode_response_body(body: bytes, content_encoding: str = "") -> str:
    """Decode HTTP response bytes, including compressed payloads."""
    encoding = content_encoding.casefold().strip()
    if encoding == "gzip" or body.startswith(b"\x1f\x8b"):
        body = gzip.decompress(body)
    elif encoding == "deflate":
        try:
            body = zlib.decompress(body)
        except zlib.error:
            body = zlib.decompress(body, -zlib.MAX_WBITS)
    return body.decode("utf-8")


def _json_request(url: str, *, timeout: float = 15.0) -> dict:
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Accept-Encoding": "gzip, deflate",
        },
    )
    with urlopen(request, timeout=timeout) as response:  # nosec: B310 - fixed Wikimedia endpoint
        body = response.read()
        headers = getattr(response, "headers", None)
        content_encoding = headers.get("Content-Encoding", "") if headers is not None else ""
        return json.loads(_decode_response_body(body, content_encoding))


def _claim_entity_ids(entity: dict, property_id: str) -> list[str]:
    values: list[str] = []
    for claim in entity.get("claims", {}).get(property_id, []):
        value = claim.get("mainsnak", {}).get("datavalue", {}).get("value")
        if isinstance(value, dict) and value.get("entity-type") == "item" and value.get("id"):
            values.append(str(value["id"]))
    return values


def _claim_years(entity: dict) -> list[int]:
    years: list[int] = []
    for claim in entity.get("claims", {}).get("P577", []):
        value = claim.get("mainsnak", {}).get("datavalue", {}).get("value")
        if not isinstance(value, dict):
            continue
        match = re.match(r"^[+-](\d{4,})-", str(value.get("time", "")))
        if match:
            years.append(int(match.group(1)))
    return years


def _runtime_minutes(entity: dict) -> int | None:
    for claim in entity.get("claims", {}).get("P2047", []):
        value = claim.get("mainsnak", {}).get("datavalue", {}).get("value")
        if not isinstance(value, dict):
            continue
        try:
            amount = float(str(value["amount"]).lstrip("+"))
        except (KeyError, TypeError, ValueError):
            continue
        unit = str(value.get("unit", ""))
        if unit.endswith("/Q7727") or unit == "1":
            return max(1, round(amount))
        if unit.endswith("/Q11574"):
            return max(1, round(amount / 60))
        if unit.endswith("/Q25235"):
            return max(1, round(amount * 60))
    return None


def _claim_quantity(entity: dict, property_id: str) -> int | None:
    for claim in entity.get("claims", {}).get(property_id, []):
        value = claim.get("mainsnak", {}).get("datavalue", {}).get("value")
        if not isinstance(value, dict):
            continue
        try:
            return max(1, round(float(str(value["amount"]).lstrip("+"))))
        except (KeyError, TypeError, ValueError):
            continue
    return None


@dataclass(frozen=True)
class TVLookup:
    series_key: str
    title: str
    year: int | None = None


@dataclass(frozen=True)
class TVMetadata:
    series_key: str
    title: str
    year: int | None
    provider: str
    confidence: float = 1.0
    genres: tuple[str, ...] = ()
    creators: tuple[str, ...] = ()
    cast: tuple[str, ...] = ()
    seasons: int | None = None
    episodes: int | None = None
    retrieved_at: str = ""

    def validate(self) -> None:
        if not self.series_key or not self.title or not self.provider:
            raise ValueError("series_key, title, and provider are required")
        if not 0 <= self.confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        if self.seasons is not None and self.seasons <= 0:
            raise ValueError("seasons must be positive")
        if self.episodes is not None and self.episodes <= 0:
            raise ValueError("episodes must be positive")


def _labels(payload: dict, entity_ids: list[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    entities = payload.get("entities", {})
    for entity_id in entity_ids:
        entity = entities.get(entity_id, {})
        labels = entity.get("labels", {})
        label = labels.get("en", {}).get("value")
        if label:
            result[entity_id] = str(label)
    return result


def _retry_after_seconds(exc: HTTPError) -> float | None:
    headers = getattr(exc, "headers", None)
    if headers is None:
        return None
    value = headers.get("Retry-After")
    if value is None:
        return None
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return None


class WikidataProvider:
    """Read-only CC0 film metadata provider backed by Wikidata's Action API."""

    name = "wikidata"

    def __init__(
        self,
        *,
        requester: Callable[[str], dict] = _json_request,
        retries: int = 5,
        retry_delay: float = 1.0,
        min_request_interval: float = 0.35,
    ):
        self.requester = requester
        self.retries = max(0, retries)
        self.retry_delay = max(0.0, retry_delay)
        self.min_request_interval = max(0.0, min_request_interval)
        self._last_request_at: float | None = None

    def _pace(self) -> None:
        if self._last_request_at is None or self.min_request_interval <= 0:
            return
        elapsed = time.monotonic() - self._last_request_at
        remaining = self.min_request_interval - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def _request(self, params: dict[str, str]) -> dict:
        url = f"{ACTION_API}?{urlencode(params)}"
        for attempt in range(self.retries + 1):
            self._pace()
            try:
                result = self.requester(url)
                self._last_request_at = time.monotonic()
                return result
            except HTTPError as exc:
                self._last_request_at = time.monotonic()
                if exc.code not in {429, 500, 502, 503, 504} or attempt >= self.retries:
                    raise
                retry_after = _retry_after_seconds(exc)
                backoff = self.retry_delay * (2**attempt)
                time.sleep(max(backoff, retry_after or 0.0))
            except URLError:
                self._last_request_at = time.monotonic()
                if attempt >= self.retries:
                    raise
                time.sleep(self.retry_delay * (2**attempt))
        raise RuntimeError("unreachable")

    def _search_query(self, query: str) -> list[dict]:
        payload = self._request(
            {
                "action": "wbsearchentities",
                "search": query,
                "language": "en",
                "type": "item",
                "limit": "20",
                "format": "json",
                "maxlag": "5",
            }
        )
        return list(payload.get("search", []))

    def _search(self, lookup: FilmLookup) -> list[dict]:
        """Search narrowly first, then broaden without weakening local validation."""
        queries = []
        if lookup.year is not None:
            queries.append(f"{lookup.title} {lookup.year}")
        queries.append(lookup.title)

        results: list[dict] = []
        seen: set[str] = set()
        for query in queries:
            for item in self._search_query(query):
                entity_id = str(item.get("id", ""))
                if entity_id and entity_id not in seen:
                    seen.add(entity_id)
                    results.append(item)
        return results

    def _entities(self, entity_ids: list[str]) -> dict:
        if not entity_ids:
            return {"entities": {}}
        return self._request(
            {
                "action": "wbgetentities",
                "ids": "|".join(entity_ids),
                "props": "labels|claims",
                "languages": "en",
                "languagefallback": "1",
                "format": "json",
                "maxlag": "5",
            }
        )

    def _select(
        self,
        lookup: FilmLookup,
        search: list[dict],
        *,
        allowed_types: set[str] = FILM_TYPES,
    ) -> tuple[dict, float] | None:
        candidate_ids = [str(item.get("id")) for item in search if item.get("id")]
        payload = self._entities(candidate_ids)
        best: tuple[dict, float] | None = None
        expected = _normalize_title(lookup.title)
        for entity_id in candidate_ids:
            entity = payload.get("entities", {}).get(entity_id, {})
            label = entity.get("labels", {}).get("en", {}).get("value", "")
            title_similarity = SequenceMatcher(None, expected, _normalize_title(str(label))).ratio()
            years = _claim_years(entity)
            year_match = lookup.year is None or lookup.year in years
            types = set(_claim_entity_ids(entity, "P31"))
            film_type = bool(types & allowed_types)
            if title_similarity < 0.88 or not year_match or not film_type:
                continue
            confidence = 0.72 + (0.18 * title_similarity) + (0.08 if year_match else 0) + (0.02 if film_type else 0)
            confidence = min(1.0, confidence)
            if best is None or confidence > best[1]:
                best = (entity, confidence)
        return best

    def fetch(self, lookup: FilmLookup) -> FilmMetadata | None:
        selected = self._select(lookup, self._search(lookup))
        if selected is None:
            return None
        entity, confidence = selected

        properties = {
            "genres": "P136",
            "directors": "P57",
            "cast": "P161",
            "countries": "P495",
            "languages": "P364",
            "keywords": "P921",
        }
        ids_by_field = {name: _claim_entity_ids(entity, prop) for name, prop in properties.items()}
        all_ids = list(dict.fromkeys(entity_id for ids in ids_by_field.values() for entity_id in ids))
        label_map = _labels(self._entities(all_ids), all_ids)

        years = _claim_years(entity)
        item = FilmMetadata(
            film_key=lookup.film_key,
            title=str(entity.get("labels", {}).get("en", {}).get("value", lookup.title)),
            year=lookup.year if lookup.year in years else (years[0] if years else lookup.year),
            provider=self.name,
            confidence=round(confidence, 4),
            genres=tuple(label_map[item] for item in ids_by_field["genres"] if item in label_map),
            directors=tuple(label_map[item] for item in ids_by_field["directors"] if item in label_map),
            cast=tuple(label_map[item] for item in ids_by_field["cast"][:20] if item in label_map),
            countries=tuple(label_map[item] for item in ids_by_field["countries"] if item in label_map),
            languages=tuple(label_map[item] for item in ids_by_field["languages"] if item in label_map),
            runtime_minutes=_runtime_minutes(entity),
            keywords=tuple(label_map[item] for item in ids_by_field["keywords"] if item in label_map),
            retrieved_at=datetime.now(timezone.utc).isoformat(),
        )
        item.validate()
        return item


class WikidataTVProvider(WikidataProvider):
    """Read-only CC0 television-series metadata from Wikidata.

    Same strict matching as the film provider (title similarity >= 0.88,
    year must match when given, entity must be a television series), so TV
    picks come from a real source and never from invented data.
    """

    name = "wikidata-tv"

    def fetch_tv(self, lookup: TVLookup) -> TVMetadata | None:
        film_lookup = FilmLookup(
            film_key=lookup.series_key, title=lookup.title, year=lookup.year
        )
        selected = self._select(
            film_lookup, self._search(film_lookup), allowed_types=TV_TYPES
        )
        if selected is None:
            return None
        entity, confidence = selected

        properties = {
            "genres": "P136",
            "creators": "P170",
            "cast": "P161",
        }
        ids_by_field = {name: _claim_entity_ids(entity, prop) for name, prop in properties.items()}
        all_ids = list(dict.fromkeys(entity_id for ids in ids_by_field.values() for entity_id in ids))
        label_map = _labels(self._entities(all_ids), all_ids)

        years = _claim_years(entity)
        item = TVMetadata(
            series_key=lookup.series_key,
            title=str(entity.get("labels", {}).get("en", {}).get("value", lookup.title)),
            year=lookup.year if lookup.year in years else (years[0] if years else lookup.year),
            provider=self.name,
            confidence=round(confidence, 4),
            genres=tuple(label_map[item] for item in ids_by_field["genres"] if item in label_map),
            creators=tuple(label_map[item] for item in ids_by_field["creators"] if item in label_map),
            cast=tuple(label_map[item] for item in ids_by_field["cast"][:20] if item in label_map),
            seasons=_claim_quantity(entity, "P2437"),
            episodes=_claim_quantity(entity, "P1113"),
            retrieved_at=datetime.now(timezone.utc).isoformat(),
        )
        item.validate()
        return item
