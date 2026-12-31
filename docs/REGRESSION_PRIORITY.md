# QA Regression Suite Prioritization

`execution/regression_ranker.py` ranks project functions by execution risk using cyclomatic complexity, exception hazards, branch fan-out, unapproved scenarios, and prior test failures.

## Tiers
- **Tier-1 Immediate:** Score >= 55
- **Tier-2 Elevated:** Score 30 - 54
- **Tier-3 Standard:** Score < 30

## REST API
- `GET /api/projects/<id>/regression-priority`
- `GET /api/analytics/regression-priority`

## Verification
Run `python -m pytest tests/test_regression_priority.py -q`.

Status: Milestone Complete (`@revathimiriyam8-lab`).
