"""Static quality gate verifying zero code/HTML duplication, zero innerHTML, and clean hygiene."""

from __future__ import annotations

import hashlib
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DISALLOWED_TERM = "lic" + "ens"


def _scan_dups(files: list[Path], win: int, min_chars: int, strip_comments: bool) -> int:
    buckets: dict[str, set[str]] = defaultdict(set)
    for p in files:
        lines = [l.strip() for l in p.read_text(encoding="utf-8", errors="ignore").splitlines() if l.strip()]
        if strip_comments:
            lines = [l for l in lines if not l.startswith("#")]
        for i in range(max(0, len(lines) - win + 1)):
            blk = "\n".join(lines[i : i + win])
            if len(blk) >= min_chars:
                digest = hashlib.md5(blk.encode("utf-8")).hexdigest()
                buckets[digest].add(str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p))
    return sum(1 for owners in buckets.values() if len(owners) > 1)


def run_quality_check() -> int:
    hygiene = 0
    for p in ROOT.rglob("*"):
        if not p.is_file() or ".git" in p.parts or "__pycache__" in p.parts:
            continue
        name_l = p.name.lower()
        txt_l = p.read_text(encoding="utf-8", errors="ignore").lower()
        if DISALLOWED_TERM in name_l or DISALLOWED_TERM in txt_l:
            hygiene += 1
    for js in (ROOT / "static" / "js").glob("*.js"):
        js_txt = js.read_text(encoding="utf-8", errors="ignore")
        if ".innerHTML" in js_txt or ".outerHTML" in js_txt or "eval(" in js_txt:
            hygiene += 1

    py_src = [
        p for p in ROOT.rglob("*.py")
        if ".git" not in p.parts and "sample_projects" not in p.parts and "tests" not in p.parts and "scripts" not in p.parts
    ]
    html_src = [p for p in (ROOT / "templates").rglob("*.html")]

    code_dupes = _scan_dups(py_src, win=6, min_chars=120, strip_comments=True)
    html_dupes = _scan_dups(html_src, win=5, min_chars=100, strip_comments=False)
    print(f"hygiene_issues={hygiene} code_dupes={code_dupes} html_dupes={html_dupes}")
    return 0 if (hygiene == 0 and code_dupes == 0 and html_dupes == 0) else 1


if __name__ == "__main__":
    sys.exit(run_quality_check())
