"""Static safety checks for JavaScript assets and HTML templates."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_no_unsafe_dom_sinks_in_js() -> None:
    for js_file in (ROOT / "static" / "js").glob("*.js"):
        content = js_file.read_text(encoding="utf-8")
        assert ".innerHTML" not in content, f"Forbidden innerHTML in {js_file.name}"
        assert ".outerHTML" not in content, f"Forbidden outerHTML in {js_file.name}"
        assert "eval(" not in content, f"Forbidden eval() in {js_file.name}"


def test_templates_contain_no_eval() -> None:
    for tpl in (ROOT / "templates").rglob("*.html"):
        content = tpl.read_text(encoding="utf-8")
        assert "eval(" not in content


def test_base_template_has_csrf_meta() -> None:
    base = (ROOT / "templates" / "base.html").read_text(encoding="utf-8")
    assert 'name="csrf-token"' in base
    assert 'name="viewport"' in base


def test_macros_template_exports() -> None:
    macros = (ROOT / "templates" / "_macros.html").read_text(encoding="utf-8")
    assert "macro project_filter_form" in macros
    assert "macro project_options" in macros
