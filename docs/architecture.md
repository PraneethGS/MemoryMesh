# Architecture and data flow

MemoryMesh is a local-first prototype with a React/Vite client, FastAPI API, SQLAlchemy persistence, and SQLite by default. Optional Gemini extraction/summarization is separate from deterministic memory decisions.

```mermaid
flowchart LR
  User[User] --> UI[React + Vite console]
  UI --> API[FastAPI endpoints]
  API --> Alias[Explicit alias registry]
  API --> Extract[Structured entry / bounded parser / optional Gemini]
  Extract --> Rules[Conflict and temporal decision engine]
  Rules --> DB[(SQLite via SQLAlchemy)]
  DB --> Facts[Memories, sources, decisions, audit]
  DB --> Deps[Dependencies and compatibility review]
  API --> Retrieval[TF-IDF relevance + entity/predicate/context/time gates]
  Retrieval --> Answer[Evidence-grounded deterministic response]
  API --> Graph[Bounded graph projection]
  Evaluator[Hand-authored synthetic fixture] --> Metrics[Offline evaluation outputs]
```

## Request flow

1. The client submits structured facts or bounded unstructured text.
2. Optional Gemini extraction produces structured candidates; deterministic extraction is the fallback and can abstain. Provider output does not make the conflict decision.
3. Explicit aliases resolve to canonical entity names; unregistered similar names remain separate.
4. Conflict rules compare normalized subject/predicate, context, values, validity intervals, source reliability, and update intent. Evidence and history are retained.
5. Dependency compatibility is recalculated from current matching evidence. Missing, disputed, or incompatible requirements trigger review, which propagates through a finite graph traversal without declaring outages.
6. Query retrieval combines TF-IDF relevance with entity/predicate focus, context handling, validity-time filtering, status, and confidence. Answers cite returned memory IDs or abstain.

Validity intervals are ISO calendar dates with inclusive endpoints; record timestamps represent ingestion time. The database and audit log are not cryptographically tamper-proof.
