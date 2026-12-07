# SNH-AI-03 submission draft — MemoryMesh

## Problem statement

Long-term AI memory becomes unreliable when information changes, conflicts, arrives late, or applies only to a particular context. Simple append/overwrite designs can lose history or surface stale statements as current truth.

## Proposed solution

MemoryMesh stores assertions with source provenance, context, effective-time intervals, record timestamps, heuristic confidence, and explanations. Its deterministic engine can reinforce, replace, modify, coexist, dispute, or reject incoming evidence while retaining historical claims. Context/time-aware retrieval returns evidence-linked results or abstains. Explicit aliases and cycle-safe transitive dependency review help resolve entity references and identify compatibility questions.

## Technology

Python, FastAPI, Pydantic, SQLAlchemy, SQLite, NetworkX, scikit-learn TF-IDF, React, TypeScript, Vite, React Flow, and Recharts. Google Gemini is optional; deterministic processing remains the fallback.

## Current verification

The final backend suite passed **56 tests**. TypeScript checking and the Vite production build completed successfully, with a 770.39 kB minified JavaScript chunk advisory. The preserved 150-case synthetic evaluator was rerun: conflict action accuracy/macro-F1 1.000/1.000; temporal and context retrieval accuracy 1.000 each; stale retrieval rate 0.000; direct dependency status accuracy 1.000. These values describe a hand-authored synthetic fixture and do not establish real-world generalization. Local decision latency was median 2.397 ms/p95 6.329 ms; retrieval latency was median 3.591 ms/p95 3.984 ms. A 13-check clean-database API smoke passed. Live browser screenshots show Conflict Center, Knowledge Graph, and a grounded query response. Detailed artifacts and limitations are in `evaluation/results/` and `final_verification_report.md`.

No independent 50–100-case challenge-set score is available. No live Gemini request was made because no secure API key was available. The submission-format page could not be read, so no format assumptions are made.

## Limitations

The application is an unauthenticated local prototype. Confidence is heuristic. Recognized negative text causes abstention rather than a first-class negative memory. Relative-date parsing is narrow. Citation membership does not prove semantic entailment, and prompt-injection safeguards do not guarantee immunity. Windows, Docker, and clean isolated install are unverified; no automated frontend E2E suite or independent challenge scorer was completed. Perfect fixture scores must not be represented as perfect accuracy in general. Do not describe this as production-ready.
