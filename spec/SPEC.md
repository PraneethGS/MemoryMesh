# Spec: MemoryMesh — V1

## Objective
Build an offline-friendly enterprise-memory demo that retains provenance and history and handles duplicates, updates, context differences, temporal claims, disputes, dependencies and evidence-based retrieval transparently. Success means functional API and UI, reproducible tests/evaluation, and no fabricated Gemini or benchmark results.

## Tech Stack
Python 3.12, FastAPI, SQLAlchemy, SQLite, Pydantic, scikit-learn TF-IDF, NetworkX, optional Google GenAI SDK; React, Vite, TypeScript, Tailwind CSS, React Flow, Recharts, Lucide; pytest.

## Commands
Backend: `python -m uvicorn app.main:app --reload --app-dir backend` (from repository root); tests: `python -m pytest backend/tests -q`; evaluation: `python evaluation/evaluate.py`; frontend: `cd frontend && npm run dev`; build: `cd frontend && npm run build`.

## Project Structure
`backend/app` domain/API, `backend/tests` automated tests, `frontend/src` UI, `data` synthetic fixtures, `evaluation` reproducible benchmark, `docs` instructions and submission content, `spec` source requirements.

## Code Style
Small typed Python services and Pydantic request/response schemas; normalized subject/predicate/context determine matching. Example: `if incoming.valid_from < current.valid_from: keep_historical(incoming)`.

## Testing Strategy
Pytest unit and API integration tests with isolated SQLite and mocked/unavailable Gemini. Run frontend production build and real API smoke tests. Evaluation computes metrics from a labeled fixture; results are generated, never hard-coded.

## Boundaries
- Always: preserve audit/history, validate untrusted inputs, never report unavailable API calls as AI results, label synthetic data and heuristic confidence, exclude secrets.
- Ask first: external deployment, paid services, destructive operations outside this new repository.
- Never: fabricate benchmark data, claim calibrated probability, or silently erase old claims.

## Success Criteria
Functional memory ingestion and explicit decision types; historical/current/future and context-aware retrieval; provenance/conflict/audit/dependency/graph APIs; interactive responsive console; repeatable demo loading; automated tests, generated evaluation results, setup and demonstration docs.

## Out of Scope (Deferred)
Multi-user auth, hosted production database, GPU/embedding/vector DB, autonomous truth adjudication, human approval workflow implementation, and deployment. Gemini is optional and must degrade honestly without credentials.

## Open Questions
None; the task requests immediate implementation and no clarification.
