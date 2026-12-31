"""Parser for Pytest verbose stdout/stderr test case outcomes."""

from __future__ import annotations

import re
from typing import Any


_CASE_LINE_RE = re.compile(
    r"^(?P<node>[^\s]+::(?P<test_name>test_[^\s]+))\s+(?P<outcome>PASSED|FAILED|ERROR|SKIPPED)\b"
)
_FAILURE_SECTION_RE = re.compile(r"^_{3,}\s+(?P<test_name>test_[^\s]+)\s+_{3,}$")


def parse_pytest_output(stdout: str, stderr: str = "") -> dict[str, Any]:
    """Parse individual test results and failure snippets from Pytest verbose output."""
    results: list[dict[str, Any]] = []
    failure_blocks: dict[str, str] = {}

    lines = (stdout or "").splitlines()
    current_fail: str | None = None
    buffer: list[str] = []

    for line in lines:
        m_case = _CASE_LINE_RE.match(line.strip())
        if m_case:
            results.append(
                {
                    "test_name": m_case.group("test_name"),
                    "node_id": m_case.group("node"),
                    "outcome": m_case.group("outcome").lower(),
                    "failure_detail": "",
                }
            )
            continue

        m_fail = _FAILURE_SECTION_RE.match(line.strip())
        if m_fail:
            if current_fail and buffer:
                failure_blocks[current_fail] = "\n".join(buffer).strip()
            current_fail = m_fail.group("test_name")
            buffer = []
            continue

        if current_fail:
            if line.startswith("=") and ("short test summary" in line.lower() or "failed" in line.lower() or "passed" in line.lower()):
                failure_blocks[current_fail] = "\n".join(buffer).strip()
                current_fail = None
                buffer = []
            else:
                buffer.append(line)

    if current_fail and buffer:
        failure_blocks[current_fail] = "\n".join(buffer).strip()

    for res in results:
        if res["test_name"] in failure_blocks:
            res["failure_detail"] = failure_blocks[res["test_name"]]

    passed = sum(1 for r in results if r["outcome"] == "passed")
    failed = sum(1 for r in results if r["outcome"] == "failed")
    errors = sum(1 for r in results if r["outcome"] == "error")
    skipped = sum(1 for r in results if r["outcome"] == "skipped")

    return {
        "results": results,
        "total_tests": len(results),
        "passed_tests": passed,
        "failed_tests": failed,
        "error_tests": errors,
        "skipped_tests": skipped,
        "stderr": (stderr or "").strip(),
    }
