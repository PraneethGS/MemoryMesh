# Engineering audit — Phase 3 consolidation

## Scope and evidence

Compared the current Version A workspace with Version B and the nested Version A archive. Fresh baseline suites before edits measured 49 passing tests for A and 47 for B. A had the larger implementation, broader tests, preserved 150-case synthetic evaluator, and stronger retrieval/evidence handling. After initial Phase 3 changes the backend suite measured 55 passing tests, and the frontend TypeScript check/build exited successfully.

## Changes implemented and tested

The current project adds explicit alias registration/canonical resolution, cycle-safe transitive dependency review reassessment, safe abstention when no server entity is identified, negation abstention, and `next <weekday>` interpretation only when an explicit ISO reference date is supplied. Regression tests cover propagation/recovery, cycles, alias collisions/isolation and query resolution, negation, missing entities, and relative dates.

## Remaining findings

The separate challenge dataset and scorer requested for Phase 3 are not complete. The 150-case development evaluator has not been freshly rerun after modifications. The frontend has no automated interaction runner, and screenshots from a live browser have not yet been captured. Live Gemini is blocked because no secure API key is provisioned; the key pasted into the earlier conversation was deliberately not reused. Dependency status propagates, but path explanations and visual indirect-impact highlights are incomplete. Negation is abstention, not first-class polarity; temporal language support is narrow. Build warning: 770.39 kB JS chunk. Docker and Windows have not been run on target platforms. The unauthenticated application is not production-ready. No license was added.

See `requirement_traceability.md` and `final_verification_report.md` for itemized coverage and verification status.
