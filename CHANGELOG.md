# Changelog

## Unreleased — Phase 3 consolidation

### Added
- Explicit entity alias registration and conservative canonical resolution.
- Canonical alias resolution at both structured and deterministic ingestion boundaries.
- Cycle-safe transitive dependency review reassessment.
- Relative next-weekday interpretation when an explicit reference date is supplied.
- Regression coverage for alias behavior, transitive dependencies, cycles, negation abstention, and missing-entity extraction.
- Security and contribution guidance, CI workflow, and optional Docker configuration.

### Changed
- Deterministic extraction abstains when an entity is missing instead of inventing `Server A`.
- Documentation now records the fresh 150-case synthetic evaluator run, clean API smoke, screenshot evidence, and remaining verification gaps without production-generalization claims.
