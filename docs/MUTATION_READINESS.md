# Mutation Readiness Guide

`generator/mutation_readiness.py` evaluates whether generated scenario categories defend against common code mutations:
- Baseline functional invocation (`positive` / any non-rejected scenario)
- Boundary value mutation (`boundary` category when threshold predicates exist)
- Guard / exception removal mutation (`exception` category)
- Branch condition inversion (`branch` coverage scenarios)

## Resilience Tiers
- **Strong:** >= 80%
- **Moderate:** 55% - 79.9%
- **Weak:** < 55%

## Endpoints
- `GET /api/projects/<id>/mutation-readiness`
- `GET /api/analytics/mutation-readiness`

## Verification
Run `python -m pytest tests/test_mutation_readiness.py -q`.

Status: Milestone Complete (`@23471a4392`).
