# Security Policy

MemoryMesh is a local demonstration prototype, not a production security boundary. It has no user authentication, authorization, tenant isolation, rate limiting, encrypted storage, or verified source identity. Do not expose its API to untrusted networks or store sensitive personal, regulated, or production secrets in it.

## Reporting a vulnerability

Do not include secrets or sensitive datasets in public issues. Contact the project maintainer through the repository’s private security-reporting channel if one is configured; otherwise, use a private direct contact. This repository does not currently declare an SLA or coordinated-disclosure program.

## Current safeguards and limits

Inputs and list/query sizes are bounded, ORM access uses parameterized queries, local CORS defaults to the Vite origin, and Gemini is optional. Prompt instructions, structured-output validation, and citation membership checks reduce some risks but do not guarantee prompt-injection resistance or semantic entailment. SQLite and its audit rows are not tamper-proof. Use a disposable local database for demonstrations and keep provider credentials outside source control.