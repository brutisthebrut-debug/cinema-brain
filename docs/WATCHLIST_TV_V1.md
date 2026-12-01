# Watchlist ranking and TV recommendations v1

## Watchlist as the candidate pool

`cinema_brain.watchlist_ranking.rank_watchlist()` ranks the films currently
on a person's Letterboxd watchlist (unwatched, `watchlist = 1`) instead of a
fixed corpus:

- Films with a canonical profile get a full taste-graph score via
  `rank_eligible_candidates`.
- Films with no canonical profile are cold-start picks, ranked by the legacy
  watchlist score (`rating*2 + liked*1.5 + list_count*0.25`), flagged with
  `cold_start: true` and `abstention_reasons: ["no_canonical_profile"]`,
  and ordered after the confident recommendations.
- Films already watched are excluded; films on no watchlist are never
  recommended.

Freshness comes from the existing Letterboxd RSS sync. `refresh_watchlist()`
wraps `sync_rss` and defaults to Daniel's `dmarlin` feed:

```bash
cinema-brain rank-watchlist \
  --db cinema_brain.db \
  --taste-graph profiles/personal_taste_graph_v1.json \
  --profiles config/canonical_horror_profiles_v1_reviewed.json \
  --profiles config/canonical_christmas_profiles_v1.json \
  --profiles config/general_recommendation_corpus_v1.json \
  --limit 10 --refresh
```

If the tracked export looks stale (latest diary entry 2026-08-01 as of
Nov 30, 2026), a fresh CSV export from Letterboxd makes the watchlist exact;
the RSS sync only covers recent activity.

## TV recommendations

`cinema_brain.tv_recommendations` recommends series from the movies a person
rates highest, matching on shared DNA:

- **Directors/creators**: +3 per shared name.
- **Genres**: +1 per shared genre.
- **Traits**: +1.5 per shared strong canonical trait (value >= 0.7).
- **Era**: +1 when the series year is within 10 years of the median year of
  the top films, +0.5 within 20 years.

Every point carries a reason string, so a pick is explainable. The candidate
corpus is `config/tv_candidate_corpus_v1.json` (18 real series with creators,
genres, themes, tone, era). Series metadata can be verified against Wikidata
with `WikidataTVProvider` (`wikidata_provider.py`), which applies the same
strict matching as the film provider (title similarity >= 0.88, year must
match, entity must be a television series Q5398426 or miniseries Q25705464).
TV picks never come from invented data.

```bash
cinema-brain tv-recommend \
  --db cinema_brain.db \
  --profiles config/canonical_horror_profiles_v1_reviewed.json \
  --profiles config/general_recommendation_corpus_v1.json \
  --min-rating 4.0 --top-n 5
```
