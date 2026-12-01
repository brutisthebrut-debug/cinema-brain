# Diary Bootstrap v1

Build a taste graph from a person's diary alone, with no Letterboxd export
and no history in the main database. This is how a second person (Keller,
a friend, anyone) gets recommendations without merging their taste into
Daniel's graph.

## Entry format

One JSON object per diary entry, in a file or a `{"entries": [...]}` wrapper:

```json
{
  "person": "keller",
  "film_key": "title:the-thing:1982",
  "stars": 4.5,
  "note": "loved the dread and the isolation",
  "watched_at": "2026-12-01",
  "completed": true,
  "glad_watched": true,
  "fit_the_moment": true
}
```

## How an entry becomes a signal

`cinema_brain.diary_signals.diary_entry_to_signal()` converts one entry into
a signal dict that `build_personal_taste_graph` already understands:

- `rating` = stars.
- `liked` when stars >= 4.0.
- `watch_count` = 1.
- `explicit_sentiment` +0.25 / -0.25 / 0 from the note, using the same
  positive/negative word lists as `taste.infer_traits`.
- `source_types` = `["diary"]`.

## Guardrails

- `completed: false` entries are excluded from taste signals entirely and
  counted in `excluded_not_completed`. A half-watched film must not teach
  the graph.
- `glad_watched: false` caps the signal strength at <= 0: finishing a film
  you regret watching never counts as a positive signal.
- `fit_the_moment: false` entries are included but flagged in
  `moment_mismatch_film_keys`, so a wrong-moment pick is visible instead of
  silently polluting the graph.
- The graph is tagged with `person` and built per person. Graphs are never
  merged: one person, one graph, one recommendation feed.

## CLI

```bash
cinema-brain diary-graph \
  --profiles config/canonical_horror_profiles_v1_reviewed.json \
  --entries data/diary/keller.json \
  --person keller \
  --output profiles/diary_taste_graph_keller.json
```

For a person with a full Letterboxd export, use `import-person-export`
instead; the diary path stays for people without an export.
