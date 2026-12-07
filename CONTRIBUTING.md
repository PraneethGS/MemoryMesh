# Contributing

Thanks for considering a contribution. This project is a local-first prototype; keep changes small, testable, CPU-friendly, and explicit about limitations. Do not add an open-source license or imply that the project is licensed; licensing remains to be selected by the owner.

## Development setup

Use Python 3.10+ and Node.js 20+. Follow the Linux/macOS or Windows setup in `README.md`. Keep API keys in an untracked `backend/.env` or environment variables. Never commit secrets, database files, build output, or local dependency folders.

## Before proposing changes

- Run `PYTHONPATH=backend python -m pytest backend/tests -q`.
- Run `cd frontend && npx tsc --noEmit && npm run build`.
- For evaluation changes, run `python evaluation/evaluate.py` and describe the fixture and limitations.
- Add focused regression tests for behavior changes. Do not alter expected labels merely to make a score improve.
- Update relevant docs when capabilities, limitations, interfaces, or measured results change.

## Pull requests

Explain user impact, changed behavior, test commands and outputs, data/schema implications, and any unverified environment-specific behavior. Include genuine screenshots for UI changes where available. Avoid bundling unrelated refactors with feature changes.