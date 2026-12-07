# Technical details

## Stack and persistence

Python/FastAPI, Pydantic, SQLAlchemy, SQLite by default, and React/TypeScript/Vite. Optional Google Gemini calls use the Google GenAI SDK when a key is configured. The deterministic memory engine works without it.

## Memory decisions

Incoming evidence is classified as `ADD`, `REINFORCE`, `REPLACE`, `MODIFY`, `COEXIST`, `DISPUTE`, or `REJECT`. Same-value evidence in a compatible context can reinforce. Explicit updates/corrections can supersede. Different contexts can coexist. Comparable overlapping contradictions remain disputed; materially weaker evidence can be rejected while retained. Text similarity alone is not treated as factual contradiction.

## Time, provenance and confidence

Dates use `YYYY-MM-DD`; interval endpoints are inclusive. `valid_from`/`valid_until` represent effective time; `recorded_at` represents ingestion time. Future-effective replacements do not close the currently valid interval before their effective date. Confidence is bounded heuristic: `clamp(0.55*reliability + 0.25*extraction + 0.12*min(independent_sources,2)/2 - 0.18*contradiction_input, 0, 1)`. Distinct supporting source IDs, not repeated records from one source, contribute corroboration. The score is not calibrated probability; reliability is caller supplied.

## Aliases and dependencies

Explicit aliases are registered using `POST /aliases` and listed using `GET /aliases`. The registry is conservative: fuzzy similarity does not merge entities. Alias resolution applies to structured and unstructured ingestion, dependency declarations, and query matching. Dependencies are reevaluated against current context/time-matched evidence and propagate `review` over a cycle-safe graph traversal. Review is a potential compatibility concern, never proof of failure. Richer path explanations/indirect impact styling remain incomplete.

## Gemini and grounding

Provider configuration uses `GEMINI_API_KEY` or `GOOGLE_API_KEY` and optional `GEMINI_MODEL`. Structured output is validated and deterministic extraction/answers remain fallbacks. Citation membership validation does not establish semantic entailment. Instructions frame stored text as untrusted but cannot guarantee prompt-injection resistance. No live provider request or token measurement was made because no secure key was available; local in-process decision and retrieval latencies were measured by the synthetic evaluator and are reported in `evaluation/results/latest.json`.

## Evaluation and verification

The preserved 150-case synthetic evaluator and its baselines are described in `evaluation_methodology.md`. The final post-change backend suite reported 56 passes; frontend type checking and production build succeeded with Vite's 770.39 kB minified chunk warning. A fresh evaluator run is recorded in `evaluation/results/latest.json` and `evaluation/results/per_case.csv`. See `final_verification_report.md` and `requirement_traceability.md` for incomplete and unverified requirements.

## Security and limitations

This is an unauthenticated local prototype without tenant isolation, rate limiting, verified source identity, or production backup/migration operations. SQLite is not a production concurrency guarantee. Deterministic extraction is narrow: recognized negation abstains rather than becoming a first-class negative memory; `next <weekday>` is resolved only with an explicit ISO reference date; broad date/timezone language is unsupported. Docker and Windows scripts are not verified on their native platforms. Do not expose the development server publicly.
