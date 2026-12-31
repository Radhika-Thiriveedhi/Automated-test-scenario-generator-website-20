# TestForge REST API Reference

- `GET /api/health` — Application health, version, and project count.
- `GET /api/dashboard` — Portfolio totals and aggregated execution summary.
- `GET /api/projects` & `POST /api/projects` — List or create projects.
- `GET /api/projects/<id>` & `DELETE /api/projects/<id>` — Inspect or cascade-delete a project.
- `POST /api/projects/sample/<key>` — Load and analyze a built-in sample project.
- `GET /api/projects/<id>/functions`, `/scenarios`, `/coverage`, `/recommendations`, `/executions`, `/suites`, `/history`, `/quality-metrics`.
- `PATCH /api/scenarios/<id>/status` — Update scenario review status (`draft`, `approved`, `edited`, `rejected`).
- `POST /api/functions/<id>/scenarios` — Create a custom test scenario.

## Analytics & Verification Endpoints
- `GET /api/projects/<id>/diagnostics` & `GET /api/analytics/diagnostics`
- `GET /api/projects/<id>/gap-audit` & `GET /api/analytics/gap-audit`
- `GET /api/projects/<id>/verify-artifacts`
- `GET /api/projects/<id>/mutation-readiness` & `GET /api/analytics/mutation-readiness`
- `GET /api/projects/<id>/regression-priority` & `GET /api/analytics/regression-priority`
