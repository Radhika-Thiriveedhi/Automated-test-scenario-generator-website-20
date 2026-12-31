"""Isolated subprocess executor for running approved Pytest suites safely."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from utils.file_handler import copy_project_tree, write_text_safe
from utils.security import build_restricted_env


def execute_pytest_in_sandbox(
    project_root: str | Path,
    test_code: str,
    timeout_seconds: int = 15,
) -> dict[str, Any]:
    """Execute generated Pytest code inside a temporary isolated directory with restricted env."""
    src_root = Path(project_root)
    if not src_root.exists():
        return {
            "returncode": -1,
            "stdout": "",
            "stderr": f"Project source path does not exist: {src_root}",
            "duration_seconds": 0.0,
            "timed_out": False,
            "dynamic_coverage": None,
        }

    with tempfile.TemporaryDirectory(prefix="tf_sandbox_") as temp_dir:
        sandbox_path = Path(temp_dir)
        project_copy = sandbox_path / "sut"
        if src_root.is_file():
            project_copy.mkdir(parents=True, exist_ok=True)
            write_text_safe(project_copy / src_root.name, src_root.read_text(encoding="utf-8", errors="replace"))
        else:
            copy_project_tree(src_root, project_copy)

        test_file = project_copy / "test_testforge_suite.py"
        write_text_safe(test_file, test_code)

        restricted_env = build_restricted_env(project_copy)
        cmd = [
            sys.executable,
            "-m",
            "coverage",
            "run",
            "--branch",
            "--source=.",
            "-m",
            "pytest",
            test_file.name,
            "-p",
            "no:cov",
            "-v",
            "--tb=short",
            "--no-header",
        ]

        start = time.perf_counter()
        timed_out = False
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(project_copy),
                env=restricted_env,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
            stdout = proc.stdout or ""
            stderr = proc.stderr or ""
            returncode = proc.returncode
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            stdout = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
            stderr = f"Execution aborted: exceeded {timeout_seconds}s sandbox timeout."
            returncode = -2

        duration = round(time.perf_counter() - start, 3)

        dynamic_coverage = None
        if not timed_out:
            cov_json_path = project_copy / "coverage.json"
            try:
                subprocess.run(
                    [sys.executable, "-m", "coverage", "json", "-o", str(cov_json_path)],
                    cwd=str(project_copy),
                    env=restricted_env,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if cov_json_path.exists():
                    cov_data = json.loads(cov_json_path.read_text(encoding="utf-8"))
                    totals = cov_data.get("totals", {})
                    # Subtract generated test file lines from SUT total when possible
                    sut_total = 0
                    sut_covered = 0
                    for fname, fdata in cov_data.get("files", {}).items():
                        if Path(fname).name == test_file.name:
                            continue
                        summary = fdata.get("summary", {})
                        sut_total += int(summary.get("num_statements", 0))
                        sut_covered += int(summary.get("covered_lines", 0))
                    if sut_total > 0:
                        dynamic_coverage = {
                            "total_lines": sut_total,
                            "covered_lines": sut_covered,
                            "percent_covered": round((sut_covered / sut_total) * 100.0, 1),
                        }
                    elif totals.get("num_statements", 0) > 0:
                        dynamic_coverage = {
                            "total_lines": int(totals.get("num_statements", 0)),
                            "covered_lines": int(totals.get("covered_lines", 0)),
                            "percent_covered": round(float(totals.get("percent_covered", 0.0)), 1),
                        }
            except Exception:
                dynamic_coverage = None

        return {
            "returncode": returncode,
            "stdout": stdout,
            "stderr": stderr,
            "duration_seconds": duration,
            "timed_out": timed_out,
            "dynamic_coverage": dynamic_coverage,
        }
