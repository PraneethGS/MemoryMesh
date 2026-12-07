# Consolidation report

## Source comparison

Version A is `/home/ubuntu/MemoryMesh`, the latest Manus working tree. Version B is the extracted `MemoryMesh-final (1)/MemoryMesh` folder. The nested Version A archive was independently extracted and inspected. Both versions are Python/FastAPI + SQLAlchemy and React/Vite applications; the nested Version A archive matches the current foundation on the main application files.

Fresh tests before edits: A had 49 passing backend tests; B had 47. A had larger backend and frontend sources, a four-part 150-case synthetic evaluator and a more extensive evaluator implementation. A also had improved API bounds, source/confidence details, query ranking, citations, telemetry, and explanations. B had a smaller suite and narrower evaluator. Its significant additive implementation was fixed-point transitive dependency review propagation, including cycle termination and reevaluation when `/dependencies` is requested. B also included a Windows PowerShell startup script and some error-handling adjustments.

## Decisions

- Retained Version A as the foundation; did not overwrite its backend, tests, UI, evaluator, or documentation with Version B.
- Ported Version B’s core monotonic dependency propagation into Version A’s dependency refresh path. Existing A endpoints and bounds remain intact. Dependency statuses are recomputed from current direct evidence and review propagates through finite entity/context pairs. Review means compatibility needs verification; it does not assert service failure.
- Added a persistent explicit alias registry with `/aliases` GET/POST. Only explicitly registered aliases resolve to canonical entities; normalized punctuation/case-only spellings are handled conservatively. Ingestion, dependencies, and query entity matching use the registry.
- Removed Version A’s unsafe fallback that invented `Server A` when text stated a Python version without identifying a server. The bounded extractor now abstains.
- Added a relative “next weekday” resolver only when the request includes an explicit ISO reference date. Without it, extraction abstains rather than guessing. Recognized negation continues to abstain; negative facts are not yet represented as a first-class polarity.
- Kept Version A’s evaluation fixtures and labels unchanged. Added tests for dependency propagation/cycles, alias behavior, negation abstention, missing entities, and explicit-date relative parsing.
- Added repository security/contribution guidance, CI, optional Docker files, and documentation. No license was selected.

## Verification after the first implementation slices

The backend suite passed 55 tests after the changes above. Frontend TypeScript check and Vite production build passed; Vite emitted its existing advisory that the minified JS chunk is 770.39 kB. The frontend has no component-test runner configured. Docker and Windows startup have not been run on their target platforms in this environment.

## Unmerged or partial features

Version B’s startup script is available for later inclusion after review and a clear distinction between reviewed and Windows-tested status. A and B differ in details of structured Gemini response validation, telemetry, graph bounds, and temporal status handling; A’s richer implementation and tests were retained instead of replacing those paths wholesale. Future work remains for first-class negative-polarity memories, broader natural-language date/timezone parsing, deeper dependency impact paths in the UI, an independent challenge evaluator, frontend automated workflow tests, and a live Gemini run. A secured Gemini environment variable was not available, so no credential was used.
