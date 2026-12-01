# AI layer v1

An optional AI layer on top of the deterministic engine. It works with no
key, no network, and no spending by default.

## What it does

- **Trait inference from text** (`infer_traits_from_text`): maps review text
  and diary notes to trait scores. Default is the local heuristic provider,
  which reuses `taste.infer_traits` phrase matching (raw match counts times
  a sentiment multiplier; scores can exceed 1 or go negative when a trait is
  contradicted).
- **Natural-language explanations** (`explain_recommendation`): narrates a
  scored film's own top matches and mismatches from the taste graph. Nothing
  is invented; it only explains what the scorer found. Cold-start picks are
  flagged as such in the text.
- **Semantic matching** (`find_similar_films`, `cosine_similarity`):
  trait-vector cosine similarity over canonical profiles. Fully offline, no
  embeddings, no external service.

## Opt-in external provider

An OpenAI-compatible provider exists for callers who want an LLM to infer
traits. It is behind an explicit opt-in flag and environment variables, and
is never required:

```python
from cinema_brain.ai_layer import infer_traits_from_text

# Local heuristics (default): no key, no network.
infer_traits_from_text("loved the dread", taxonomy)

# External provider: only with opt-in and a key set.
infer_traits_from_text(
    "loved the dread", taxonomy, opt_in=True
)
```

Environment variables:

- `CINEMA_BRAIN_AI_API_KEY` (required when opted in)
- `CINEMA_BRAIN_AI_BASE_URL` (default `https://api.openai.com/v1`)
- `CINEMA_BRAIN_AI_MODEL` (default `gpt-4o-mini`)

`get_ai_provider(opt_in=True)` raises `ValueError` when no key is set, so a
missing key fails loudly instead of silently falling back to a paid call.
The provider asks for JSON only, validates the response shape, and ignores
trait ids outside the taxonomy. `AIProviderError` is raised on any unusable
response.
