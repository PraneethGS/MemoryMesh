# MemoryMesh

**Conflict-aware long-term AI memory** — a local-first prototype for retaining evidence, valid time, context, provenance, confidence factors, disputes, and dependency assumptions.

SNH 2026 · AI Track · SNH-AI-03.

Text ingestion validates embedded `YYYY-MM-DD` calendar dates before extraction.
Both extraction modes reject text containing explicit English negation markers:
whole-word `not`, `never`, `without`, `cannot`, `unavailable`, the phrase
`no longer`, and common auxiliary contractions such as `doesn't`, `can't`,
and `won't` (straight or curly apostrophes). The check applies to the entire
input, including quotes, and can reject mixed statements. It does not recognize
every implicit or multilingual negation. Structured entry and stored facts
retain their existing behavior. Conflict detection and retrieval do not model
polarity.

## Problem and solution

Organizational facts are duplicated, arrive late, apply in different contexts, or conflict. Blind append/overwrite memory can lose evidence or return stale claims as current. MemoryMesh stores source-backed assertions and classifies incoming evidence as `ADD`, `REINFORCE`, `REPLACE`, `MODIFY`, `COEXIST`, `DISPUTE`, or `REJECT`, with prior facts and decision explanations retained.

The backend uses FastAPI, Pydantic, SQLAlchemy, SQLite, NetworkX, and scikit-learn TF-IDF. The frontend uses React, TypeScript, Vite, React Flow, and Recharts. Gemini is optional; deterministic memory decisions and fallback responses work without an external provider. Explicit aliases are registered through `/aliases`; fuzzy matches do not merge entities. Dependency review propagates transitively and terminates on cycles. It means compatibility needs review, not that a system failed.

## Architecture

```mermaid
flowchart LR
  UI[React + Vite] --> API[FastAPI]
  API --> A[Explicit alias registry]
  API --> X[Structured / deterministic / optional Gemini extraction]
  X --> C[Conflict + temporal decisions]
  C --> DB[(SQLite / SQLAlchemy)]
  DB --> E[Evidence, sources, decisions, audit]
  DB --> D[Dependency review]
  API --> R[TF-IDF + entity, predicate, context and time gates]
  API --> G[Graph projection]
  F[Hand-authored 150-case fixture] --> EV[Offline evaluator]
```

See `docs/architecture.md`, `docs/technical_details.md`, `docs/consolidation_report.md`, and `docs/requirement_traceability.md`.

## Requirements

Python 3.10+, Node.js 20+, npm, and a CPU. Gemini is optional. No license has been selected; users should not assume reuse rights beyond what the repository owner grants.

### Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp backend/.env.example backend/.env  # optional local config; never commit this file
PYTHONPATH=backend python -m uvicorn app.main:app --reload --port 8000
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`; API docs are at `http://localhost:8000/docs`. Alternatively, `bash start.sh` installs dependencies and launches both local processes.

### Windows PowerShell

Run `./start.ps1` from PowerShell. It uses Python `py -3`, creates `.venv`, installs backend/frontend dependencies, starts the API, and serves Vite. This script was reviewed but not executed on Windows in this environment.

### Optional Docker

`docker compose up --build` starts the API and Vite development server with a named SQLite data volume. Docker is an optional local-development configuration and has not been runtime-tested here. Do not expose it as a production service.

## API

Interactive OpenAPI docs: `/docs`. Key routes include `POST /memories/structured`, `POST /ingest`, `GET /memories`, `GET /query`, `GET/POST /dependencies`, `GET/POST /aliases`, `GET /graph`, `GET /conflicts`, `GET /sources`, `GET /audit`, `GET /telemetry`, and `POST /demo/load`. List/query work is bounded; see generated OpenAPI for request schemas and limits.

## Tests and evaluation

```bash
PYTHONPATH=backend python -m pytest backend/tests -q
python evaluation/evaluate.py
cd frontend && npx tsc --noEmit && npm run build
```

At the final recorded post-change run, backend tests were **56 passed**; TypeScript and Vite build passed, with a 770.39 kB minified JavaScript chunk warning. The 150-case hand-authored synthetic evaluator was freshly rerun (2026-12-07 16:44 UTC): conflict action accuracy/macro-F1 1.000/1.000 (60 cases), temporal retrieval accuracy 1.000 (40), context retrieval accuracy 1.000 (30), stale retrieval rate 0.000, and direct dependency status accuracy 1.000 (20). Local in-process CPU decision latency was median 2.397 ms/p95 6.329 ms; retrieval latency median 3.591 ms/p95 3.984 ms. These scores are fixture performance, not estimates of production generalization; the independent Phase 3 challenge dataset/scorer is incomplete. See `evaluation/results/latest.json`, `evaluation/results/per_case.csv`, and `docs/evaluation_methodology.md`.

## Time, confidence, aliases and AI boundaries

Validity intervals use strict ISO calendar dates with inclusive endpoints; ingestion time is separate. Deterministic extraction handles a small set of infrastructure forms, abstains on recognized negation or missing server identity, and resolves `next <weekday>` only with an explicit ISO reference date. It is not a general language parser. Confidence is a bounded heuristic, not a calibrated probability; source reliability is user supplied. Gemini's structured outputs and citations are validated, but citation membership is not semantic entailment and prompt-injection resistance is not guaranteed.

## Security and limitations

This is an unauthenticated local prototype. Do not expose it to untrusted networks or store sensitive data. It lacks authentication, authorization, rate limiting, verified source identity, production database migrations, backup/recovery, and human dispute adjudication. SQLite audit rows are not tamper-proof. A live browser smoke showed the Conflict Center, Knowledge Graph, and grounded Query Workbench using synthetic data; screenshots are in `docs/screenshots/`. No automated frontend interaction suite, clean isolated install, native Windows run, Docker runtime run, or live Gemini request was performed. The independent challenge evaluator remains incomplete. See `SECURITY.md` and `docs/final_verification_report.md`.

## Project materials

Consolidation, methodology, verification, technical details, requirement traceability, submission narrative, and a demo script are under `docs/`. UI screenshots: [Overview](docs/screenshots/overview-demo.webp), [Conflict Center](docs/screenshots/conflict-center.webp), [Knowledge Graph](docs/screenshots/knowledge-graph.webp), and [Query answer](docs/screenshots/query-answer.webp). No open-source license was added.
