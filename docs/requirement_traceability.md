# Requirement traceability — Phase 3 final status

**Verified** means the relevant check passed in this session. **Partial** means bounded implementation or evidence exists but the full requirement remains unmet. **Pending / unverified** means no adequate implementation or runtime evidence is available. **Blocked** means access or credentials were unavailable.

| Requirement | Implementation | Evidence | Status / limitation |
|---|---|---|---|
| Conflict actions (replace/modify/coexist/reject/dispute/reinforce) | `backend/app/main.py:ingest_fact` and decision rules | 56 backend tests; fresh 60-case fixture accuracy and macro-F1 1.000 | Partial: synthetic fixture; no human-adjudicated outcomes |
| Temporal validity/history | `Memory.valid_from/valid_until`, `recorded_at`, query filters | Backend tests; fresh 40-case temporal accuracy 1.000 | Partial: ISO day-granularity, inclusive boundaries; no timezone/general date-language support |
| Provenance/confidence | Source, Decision, AuditEvent, confidence factors | Backend tests; provenance retrieval cases 5/5 | Verified within tests; heuristic and SQLite audit are not calibrated/immutable |
| Explicit aliases | `EntityAlias`, `/aliases`, canonical resolution in ingestion, dependency, query | Regression tests include structured and deterministic ingestion; clean API smoke | Verified for explicitly registered aliases; no fuzzy merge or full entity-management workflow |
| Negation | Bounded deterministic parser abstains on recognized negative statements | Negation regression test | Partial: no first-class negative claims |
| Relative date | `reference_date`; `next <weekday>` only | Relative date regression test | Partial; without reference date abstains; no timezone handling |
| Direct/transitive dependencies | `refresh_all_dependencies`; dependency endpoints | propagation, recovery, cycle tests; fixture direct status accuracy 1.000/20 | Partial: transitive logic exists but evaluator does not score it; richer paths/graph impact highlights absent |
| Knowledge graph | `/graph`, React Flow UI | API limit checks; live browser graph view and screenshot | Partial: indirect impact visualization not implemented |
| Grounded answers / injection boundaries | evidence-grounded deterministic output and optional Gemini | Backend and mocked-provider tests; live synthetic query inspection | Partial: citation membership is not entailment; no immunity claim |
| Live Gemini | Optional Google GenAI integration | No secure key present | Blocked; no live request |
| Existing evaluator | 150 synthetic cases: 60 conflict, 40 temporal, 30 context, 20 dependency/provenance | Fresh run 2026-12-07 16:44 UTC; results in `evaluation/results/latest.json` and `per_case.csv` | Verified as fixture execution; performance is not a production/generalization claim |
| Independent challenge set | Not complete | Existing fixture is not represented as an independent challenge set | Pending; separate frozen 50–100 case challenge/scorer absent |
| Frontend build | TypeScript/Vite | `npx tsc --noEmit && npm run build` exit 0 | Verified; 770.39 kB minified chunk advisory |
| Frontend UI workflow and evidence | React screens | Manual live browser checks; screenshots under `docs/screenshots/` | Partial: no automated frontend E2E/workflow suite; formal accessibility/performance audit absent |
| API integration | FastAPI routes and SQLite | 13 clean-database smoke checks passed; details in final verification report | Verified for listed scenarios; not a full service deployment test |
| CI/security/contribution docs | `.github/workflows/ci.yml`, `SECURITY.md`, `CONTRIBUTING.md` | Files present, locally reviewed | Partial: no GitHub Actions execution |
| Docker/Windows | Dockerfile/compose and `start.ps1` | Config/script included | Unverified: no Docker or native Windows runtime |
| Clean isolated install | requirements and npm lockfile workflow | Not run | Unverified |
| License | Intentionally absent | Owner selection required | Not added; no rights asserted |
| Submission format / editable deck | Markdown submission narrative and demo script | Official format page did not yield readable content | Partial/blocked: no unsupported format assumptions; editable PPTX/PDF not created |
| GitHub publication / form submission | Not performed | User did not authorize external publication/submission | Not performed |

## Final fresh verification summary

The final backend run reported **56 passed**. The frontend TypeScript and production build completed with exit 0 and the noted chunk-size warning. The 150-case fixture reported conflict action accuracy/macro-F1 1.000/1.000, temporal/context accuracy 1.000/1.000, stale retrieval 0.000, and direct dependency status accuracy 1.000. Local decision latency was median 2.397 ms/p95 6.329 ms; retrieval latency median 3.591 ms/p95 3.984 ms. These are CPU timings on synthetic local fixtures only. Clean API smoke passed 13 checks after a discovered alias integration gap was fixed and regression-tested. See `docs/final_verification_report.md` for caveats and exclusions.
