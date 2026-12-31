# TestForge — Automated Test Scenario Generator

TestForge is a Python + Flask static AST analysis workbench that inspects Python source code without executing it, derives positive, negative, boundary, exception, branch, and edge-case test scenarios, renders clean Pytest templates, and executes approved suites in a restricted temporary sandbox.

## Key Capabilities

- **Zero-API Static AST Engine**: Uses Python's `ast` module and `Radon` to inspect functions, class methods, parameters, defaults, conditional branches, loops, exception hazards, and cyclomatic complexity without importing or executing uploaded code on the main server.
- **Automated Test Scenario Generation**: Produces positive branch paths, smart boundary thresholds (`K-1, K, K+1`, zero, length edges), explicit `pytest.raises` exception cases, negative domain/type probes, and targeted branch completion cases.
- **Human-in-the-Loop Scenario Review**: Distinguishes statically verified return outcomes from type-probe suggestions so engineers can inspect, edit expected outputs, remove duplicates, score assertion strength, or build custom inputs before execution.
- **Isolated Pytest Sandbox Runner**: Copies target source files and approved Pytest suites into a scrubbed temporary folder with restricted environment variables, a 15-second timeout, and `coverage.py` branch tracking.
- **Analytics, Comparison & Reporting**: Tracks analysis history across versions, surfaces prioritized recommendations, renders Chart.js dashboards, and exports formatted ReportLab PDFs and CSV matrices.

## Tech Stack

- **Backend**: Python 3.11+, Flask 3.0, SQLite
- **Analysis & Data**: Python `ast`, Radon, Pandas
- **Testing & Coverage**: Pytest, `coverage.py`
- **Reports & Frontend**: ReportLab, HTML5, CSS3, Bootstrap 5 (customized warm alabaster, deep soot, kiln rust, and olive sage zero-blue theme), Chart.js

## Running Locally

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5060` in your browser.

## Running Automated Tests

```bash
pytest
```
