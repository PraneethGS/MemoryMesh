# MemoryMesh demo script — under five minutes

Use synthetic data only. Start backend and Vite using the README and open Overview. Explain that the prototype retains source, context, effective dates, ingestion time, conflict status, and prior evidence; confidence is a heuristic.

Click **Load demo** and show the synthetic overview. Open Conflict Center to compare disputed evidence with its source and explanation. Explain that weaker incompatible claims can be rejected while remaining available for review.

In Query Workbench ask a version question, specify Production, then select an earlier as-of date. Show valid interval, source, status and citations. State that day endpoints are inclusive and a blank context can return more than one context-labelled claim.

Open `/docs` and register an explicit alias using `POST /aliases`; query by that alias and show the canonical entity. Add direct dependencies and show review propagation in `/dependencies`. Explain that this indicates possible incompatibility, not an outage.

If a live Gemini key and fresh provider verification are not available, demonstrate only deterministic or structured entry and say so explicitly. Show the negation abstention behavior. Close by stating that the independent challenge set, full post-change evaluation, browser E2E, live provider verification, and production security work remain incomplete. Never claim production readiness or zero hallucinations.
