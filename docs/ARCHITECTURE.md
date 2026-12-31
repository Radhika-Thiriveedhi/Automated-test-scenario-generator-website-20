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
