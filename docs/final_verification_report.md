# Final verification report — 2026-12-07

This report distinguishes verified behavior from incomplete, blocked, and unverified requirements. The project remains a local prototype, not a production deployment.

## Verified

- Baseline comparison before edits: Version A backend suite **49 passed**; Version B **47 passed**. Version A was retained as the base with selected Version B improvements ported.
- Final backend suite: `PYTHONPATH=backend python -m pytest backend/tests -q` — **56 passed** after adding alias canonicalization coverage to structured and deterministic ingestion.
- Frontend: `cd frontend && npx tsc --noEmit && npm run build` — exit 0. Vite warns that the minified JS chunk is **770.39 kB** (above its 500 kB advisory threshold).
- Offline synthetic evaluator: `python evaluation/evaluate.py` — freshly rerun 2026-12-07 16:44 UTC; 150 cases total. Conflict action accuracy/macro-F1 1.000/1.000 (60 cases); temporal retrieval accuracy 1.000 (40); context retrieval accuracy 1.000 (30); stale retrieval rate 0.000 (50 nonempty temporal/context cases); direct dependency status accuracy 1.000 (20). Local in-process CPU decision latency median 2.397 ms/p95 6.329 ms (300 calls); retrieval latency median 3.591 ms/p95 3.984 ms (350 calls). Full machine-readable outputs are `evaluation/results/latest.json` and `evaluation/results/per_case.csv`.
- Clean SQLite `TestClient` API smoke: **13 checks passed** for health, demo loading/idempotence, aliases, structured and unstructured alias ingestion, query, dependency create/list and limit enforcement, graph and limit enforcement. The smoke caught a genuine alias-resolution gap; it was fixed and covered by the final 56-test suite.
- Live browser inspection of the synthetic demo confirmed visible Conflict Center records, graph nodes/relations, and a grounded query response with retrieved memory citations. Screenshots are included under `docs/screenshots/`.
- A verified Phase 1 checkpoint ZIP is retained outside the repo. The final GitHub-ready ZIP was tested with `zipfile.testzip`; all 50 included files passed CRC integrity checks. The archive scan found no databases, `node_modules`, build output, Python caches, `.git`, non-example `.env` files, or credential-like values. The source project itself contains only a blank Gemini key in `.env.example`.

## Partial or incomplete

- The existing 150-case fixture is synthetic and authored for scenario coverage; it is **not** the separate independent frozen 50–100-case challenge set requested by Phase 3. That dataset/scorer was not completed. Perfect fixture metrics must not be interpreted as real-world generalization.
- Dependency review propagates transitively and is cycle-safe, but the evaluator scores direct dependency fixtures; rich dependency path explanations and indirect-impact graph highlighting are not complete.
- Browser workflows were manually inspected, but no automated frontend interaction/E2E suite was added. Accessibility/performance audits are not complete.
- CI workflow, Docker configuration, and Windows startup script are included but were not run in GitHub Actions, Docker, or native Windows. A clean isolated dependency installation was not verified.
- Submission-format URL supplied in the task document could not be extracted by the web reader. No format-specific requirements have been inferred or fabricated.

## Blocked / not performed

- No secure Gemini credential was available in the environment; no live Gemini provider request was made. Mocked provider tests remain in the backend suite. A credential pasted in earlier conversation was not reused or copied into deliverables.
- No GitHub publication or hackathon form submission was performed.
- No open-source license was selected or added. Reuse rights therefore remain for the owner to decide.
- No editable PPTX/PDF was created; the submission narrative and demo materials are in Markdown. No claims are made about an official deck template because the format page was inaccessible.

## Material limitations and safety notes

The alias registry is explicit and conservative; unregistered similar names remain separate. Deterministic extraction supports a bounded set of infrastructure facts, abstains on recognized negation or missing server identity, and interprets `next <weekday>` only with an explicit ISO reference date. It is not a general language parser and has no timezone conversion. Confidence remains a heuristic, not a calibrated probability. Citation membership validation does not establish semantic entailment, and prompt-injection immunity is not claimed. The app is unauthenticated, lacks authorization/rate limits and production migration/backup support, and should not be exposed to untrusted networks or used for sensitive data.
