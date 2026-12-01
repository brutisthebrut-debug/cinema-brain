# Algorithm expansion v1

## Beyond horror

The engine is no longer horror-only. `config/trait_registry_general_v1.json`
adds 27 genre traits (drama, comedy, romance, thriller, sci-fi, animation,
documentary, action, mystery) on top of the 45 general v1 traits and the 22
Christmas traits (94 traits total). `config/general_recommendation_corpus_v1.json`
is a 20-film multi-genre candidate corpus, and `config/golden_general_v1.json`
seeds a general golden validation set (10 records, `status: seed`,
`reviewed: false`). The Christmas set (`trait_registry_christmas_v1.json`,
67 traits; `canonical_christmas_profiles_v1.json`, 31 films, 155
assignments, `status: candidate_review`) stays as-is.

## How it tests better

- The general golden set extends validation beyond horror; golden sets stay
  seed-only until a human reviews them.
- `score_canonical_films` now reports `provisional_trait_count` per film:
  how many of its active traits come from provisional (thin-evidence) taste
  data. Predictions stay frozen once made; this only exposes evidence quality.

## How it recommends better

### Confidence handling

`rank_eligible_candidates` abstains with `provisional_evidence_only` when a
film's active traits are ALL provisional, unless `require_learned_traits`
is set to `False`. A film should not be recommended on guesses alone.

### Cold-start handling

With `include_cold_start=True` and a `cold_start_scores` map (for example
the legacy watchlist score), abstained films that carry a fallback score are
returned separately as `cold_start_recommendations`: flagged
(`cold_start: true`, `fallback_score`), ranked by fallback score after the
confident recommendations, and removed from the abstention list. Off by
default, so existing callers see no change.

### Diversity

`build_diverse_slate` accepts `min_novelty` (0.0-1.0, default 0.0). At each
pick, candidates whose trait novelty against the already-selected films is
below the floor are skipped while any candidate clears it. When nobody
clears the floor, the best remaining candidate is taken anyway and counted
in `slate_metrics.novelty_floor_skipped`. A floor of 0.0 keeps the old
behaviour exactly.

## North Star

Recommendation Trust (glad-watched share) is unchanged as the North Star:
`learning.recommendation_trust()` aggregates it alongside completion and
moment-fit rates, and the outcome booleans `glad_watched` /
`fit_the_moment` are now stored in `recommendation_outcomes` (with a
PRAGMA-based migration for existing databases).
