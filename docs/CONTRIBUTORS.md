# TestForge Contributors

## Core Architecture & Platform Owner
- **Radhika Thiriveedhi (`@Radhika-Thiriveedhi`)** — AST engine, Flask routes, security hardening, template macro refactoring, diagnostics, gap auditor, and artifact verification.

## Quality Gates
1. `python scripts/check_quality.py`
2. `python scripts/verify_platform.py`
3. `python -m pytest -q`

## PR Verification
Every feature branch merges cleanly into `main` only when static duplication is zero and all tests pass.

## Reference Docs
- `docs/ARCHITECTURE.md`
- `docs/SECURITY.md`
- `docs/API_REFERENCE.md`

## Feature Analytics Contributors
- **Nagaphanisree Meesala (`@23471a4392`)** — `generator/mutation_readiness.py`, `/api/analytics/mutation-readiness*`, and `docs/MUTATION_READINESS.md`.
- **Revathi Miriyam (`@revathimiriyam8-lab`)** — `execution/regression_ranker.py`, `/api/analytics/regression-priority*`, and `docs/REGRESSION_PRIORITY.md`.
