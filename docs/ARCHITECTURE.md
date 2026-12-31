# TestForge Architecture

## Core Layers
- `scanner/`: AST extraction of files, classes, functions, imports, and typed parameters.
- `analyzer/`: Cyclomatic complexity, branches, boundaries, exceptions, and `diagnostics.py` readiness scoring.
- `generator/`: Positive, negative, boundary, exception, branch, and edge scenario synthesis + Pytest rendering.
- `coverage/`: Function, branch, line coverage, missing test gap detection, and `coverage_gap_auditor.py` traceability.
- `execution/`: Isolated scrubbed-env Pytest runner and `artifact_verifier.py` validation.
- `routes/api_routes.py`: JSON REST API endpoints with `no-store` caching headers.

## Database Schema
SQLite foreign-key enforced schema in `database/schema.sql` managed via `database/db.py` helpers.

## Scenario Taxonomy
- **Positive & Negative:** Happy-path typed defaults vs invalid/null perturbations.
- **Boundary:** `K-1`, `K`, `K+1`, zero, and collection length edges.
- **Exception & Branch:** Explicit `raise` guards and uncovered AST branch predicates.

See `docs/SECURITY.md` for CSRF, header hardening, and sandbox isolation controls.

## Diagnostics & Auditing
`analyzer/diagnostics.py`, `coverage/coverage_gap_auditor.py`, and `execution/artifact_verifier.py` provide full-lifecycle quality scoring.
