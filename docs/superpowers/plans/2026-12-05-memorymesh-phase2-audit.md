# MemoryMesh Phase 2 Audit and Improvements Implementation Plan

> **For agentic workers:** Use a test-first, task-by-task workflow. Each slice must pass its focused tests before integration; do not commit unless requested.

**Goal:** Correct the highest-risk temporal, persistence, Gemini, evaluation, and UI defects found in the independent audit, then document verified coverage and remaining risks.

**Architecture:** Preserve the local-first FastAPI/SQLAlchemy/SQLite service, existing deterministic decision engine, optional Google GenAI SDK, and React console. Add safeguards at the relevant boundaries, exercise production paths in isolated databases, and keep generated benchmarks synthetic and explicitly limited.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, Pydantic, SQLite, Google GenAI SDK, pytest, React, Vite, TypeScript, Vitest/Testing Library if compatible with the current toolchain.

**Spec:** `spec/SPEC.md`

## Global constraints

- Preserve existing API behavior unless a test documents an intentional correction.
- Keep date semantics at day granularity and separate valid time from ingestion time.
- Never fabricate model outputs, citations, token usage, benchmark labels, or performance gains.
- Keep secrets out of source, logs, and generated artifacts; Gemini remains optional.
- Keep the demo CPU-compatible and avoid adding hosted services or infrastructure.
- Label synthetic evaluation and heuristic confidence; do not claim generalization from fixtures.
- Do not implement multi-user authentication, hosted persistence, or autonomous truth arbitration; disclose the unauthenticated local-prototype boundary.

## Review focus

- A negated or ambiguous statement must never become an affirmative fact; cover unsupported negation in extraction tests.
- A malformed or timestamp-shaped validity date must not silently become an open-ended interval; cover strict input validation and interval order.
- A future-effective replacement must leave the currently effective fact queryable; cover default and explicit as-of queries.
- A Gemini result with invalid JSON, malformed claims, missing usage metadata, or unsupported citations must not be presented as a successful grounded result; mock each provider boundary.
- A context-specific query must not return a conflicting claim from another specific context; cover exact-context preference and the General fallback policy.

---

### Task 1: Correct date, polarity, context, and future-effective behavior

**Files:** `backend/app/main.py`; `backend/tests/test_memorymesh.py`

**Interfaces:** Keep `ingest_fact(db, fact, ...)`, `deterministic_extract(text, context, effective)`, and `/query` routes backward compatible. Use strict ISO calendar-date parsing; date fields in request models should reject invalid nonempty values.

- [ ] Add failing tests `test_malformed_validity_dates_are_rejected_without_writes`, `test_deterministic_extraction_does_not_assert_negated_fact`, `test_general_context_does_not_conflict_with_specific_context`, `test_context_query_prefers_specific_context_over_general`, and `test_future_replacement_keeps_current_fact_active_until_effective_date`.
- [ ] Run each focused test and confirm the relevant failure.
- [ ] Implement exact date parsing and request validation, conservative rejection of negated deterministic patterns, exact ingestion-context identity, retrieval-only General fallback, and future-state lifecycle handling.
- [ ] Re-run focused tests and the existing backend suite; retain inclusive day-boundary semantics.

### Task 2: Enforce persistence integrity and bound API work

**Files:** `backend/app/database.py`; `backend/app/main.py`; `backend/tests/test_memorymesh.py`

**Interfaces:** Preserve existing SQLAlchemy models and endpoint response shapes where possible; list APIs may add backward-compatible pagination metadata and default limits.

- [ ] Add failing tests `test_sqlite_foreign_keys_reject_orphan_memory_sources`, `test_memory_list_is_bounded_and_stably_ordered`, and `test_telemetry_list_is_bounded`.
- [ ] Enable SQLite foreign-key checks on every SQLite connection and verify behavior on the test engine.
- [ ] Add validated list limits and stable ordering; update the frontend clients to accept the resulting list response contract if the API shape changes.
- [ ] Re-run persistence, API, and list-bound tests; document that `create_all` is not a general schema-migration system.

### Task 3: Harden Gemini extraction, answers, and telemetry

**Files:** `backend/app/main.py`; `backend/app/database.py`; `backend/tests/test_memorymesh.py`; `backend/.env.example`; `docs/technical_details.md`

**Interfaces:** Retain `GEMINI_API_KEY`/`GOOGLE_API_KEY` and `GEMINI_MODEL`. Keep deterministic fallback explicit. Telemetry may add nullable `total_tokens` and a bounded error/fallback category; any schema extension must include a safe upgrade path for an existing SQLite file.

- [ ] Add mocked-provider tests for valid single/multi-fact JSON, invalid JSON, wrong top-level type, malformed-only/mixed rows, provider timeout/quota/authentication errors, actual usage metadata, cited IDs outside selected evidence, and disputes that must remain disclosed.
- [ ] Run provider tests before implementation and confirm they fail for the current code.
- [ ] Use the installed supported Google GenAI SDK, a bounded request timeout, structured response validation, actual `usage_metadata` only when provided, elapsed failure timing, and non-sensitive failure categories.
- [ ] Make grounded answers return structured text plus selected-memory citations; validate citation IDs against retrieved memories, retain deterministic provenance/conflict disclosure, and fall back when validation fails. Explicitly document that citation validation is not a proof of semantic entailment.
- [ ] Re-run mocked-provider tests and the full backend suite. Do not reuse the previously shared test credential; no live calls are authorized by this plan.

### Task 4: Evaluate production behavior with a broader labeled fixture

**Files:** `data/evaluation_dataset.json`; `evaluation/evaluate.py`; `evaluation/results/latest.json`; `evaluation/results/`; `backend/tests/`

**Interfaces:** Keep `python evaluation/evaluate.py` as the entry point. Each case must be evaluated against a fresh isolated DB; production retrieval cases must call `run_query` with the same query, as-of date, and context as their labels.

- [ ] Add dataset validation tests for unique case IDs, expected action labels, required inputs, duplicate scenarios, and per-domain/phenomenon coverage.
- [ ] Add independently authored cases for conflict actions, temporal retrieval, context-only retrieval, and dependency/provenance; retain difficult and ambiguous cases with explicit abstain/uncertain expectations rather than changing labels to boost accuracy.
- [ ] Separate the deliberately naive baseline from a matched context/time-aware lexical baseline; record confusion matrix, accuracy, macro precision/recall/F1, per-action metrics, retrieval/stale rates, dependency precision/recall, and per-case outcomes.
- [ ] Repeat decision and retrieval timing under a fixed warm-up/repetition protocol; report median and p95 only with raw sample count and environment metadata. Keep model/network latency separate.
- [ ] Run evaluator twice, compare deterministic metrics/labels, save JSON and CSV, and update all user-facing claims to match fresh output.

### Task 5: Fix UI state, accessibility, and testable interactions

**Files:** `frontend/src/main.tsx`; `frontend/src/styles.css`; `frontend/package.json`; `frontend/src/**/*.test.tsx`

**Interfaces:** Preserve the existing dashboard and route/view names. Keep public API payloads synchronized with backend definitions; lazy-load graph/chart-heavy views only if production build measurements confirm a smaller initial chunk.

- [ ] Add frontend tests for memory loading/error/empty states, demo decision-count formatting, health-state rendering, ingestion/query payloads, conflict evidence, and citation display.
- [ ] Add visible/programmatic names for collapsed navigation and placeholder-only controls; expose the current view, improve placeholder contrast, and provide text alternatives for chart/graph content.
- [ ] Correct the Explorer false-empty state and the demo-load decision-map display; do not add human dispute adjudication because `spec/SPEC.md` explicitly defers it.
- [ ] Run frontend tests, type-check, and production build; compare route chunks before retaining any code-splitting change.

### Task 6: Add audit and requirement-traceability deliverables

**Files:** `docs/audit_report.md`; `docs/requirement_traceability.md`; `README.md`; `docs/technical_details.md`; `docs/submission_content.md`; `docs/demo_script.md`

**Interfaces:** Link reports using relative Markdown links. Map each spec requirement to evidence in implementation, API, UI, tests, and evaluation; mark unverified/deferred items explicitly.

- [ ] Draft the static-audit findings with severity, code evidence, impact, remediation, and verification status; distinguish code-confirmed defects from deployment/model-dependent risks.
- [ ] Build the requirement matrix from `spec/SPEC.md`, not from feature names in prose.
- [ ] Update Gemini chronology with the one successful 2026-12-05 `gemini-3.5-flash-lite` extraction smoke test (3,239.9 ms); token counts were not recorded in that run and must remain unavailable.
- [ ] Update benchmark claims only after running the corrected evaluator; describe all residual scope and verification limitations.

### Task 7: Final verification and submission readiness

**Files:** All changed files and generated evaluation artifacts.

- [ ] Run `PYTHONPATH=backend python -m pytest backend/tests -q`.
- [ ] Run `python evaluation/evaluate.py` and validate its JSON/CSV outputs.
- [ ] Run frontend tests, `npx tsc --noEmit`, and `npm run build` from `frontend/`.
- [ ] Run backend and frontend together and smoke-test health, demo idempotence, ingestion, current/historical/future/context retrieval, conflicts, dependencies, graph, evaluation, and telemetry.
- [ ] Review `git diff --check`, ignored/generated files, documentation consistency, archive contents if refreshed, and the final traceability gaps before reporting results.
