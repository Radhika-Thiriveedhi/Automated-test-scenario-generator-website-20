"""PDF & CSV report generation service using ReportLab (strictly zero-blue palette)."""

from __future__ import annotations

import csv
import io
import sqlite3
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from models.function_model import FunctionModel
from models.project_model import ProjectModel
from models.report_model import ReportModel
from models.test_case_model import TestCaseModel
from models.test_suite_model import TestSuiteModel
from services.coverage_service import get_project_coverage_details
from utils.file_handler import ensure_directory, sanitize_filename


# Zero-blue ReportLab palette matching TestForge's Warm Parchment & Kiln Rust identity
CHARCOAL = colors.HexColor("#1f1d1a")
WARM_PAPER = colors.HexColor("#f7f4ee")
MUTED_STONE = colors.HexColor("#ebe5d9")
HAIRLINE = colors.HexColor("#d6cfc2")
KILN_RUST = colors.HexColor("#b44326")
OLIVE_SAGE = colors.HexColor("#2f5e42")
OCHRE = colors.HexColor("#a46012")
INK_MUTED = colors.HexColor("#5c554b")


def generate_pdf_report(
    conn: sqlite3.Connection,
    project_id: int,
    reports_dir: Path,
    report_type: str = "executive_pdf",
) -> dict[str, Any]:
    """Generate a polished, zero-blue PDF analysis & test coverage report with ReportLab."""
    project = ProjectModel.get_by_id(conn, project_id)
    if not project:
        raise ValueError(f"Project {project_id} not found.")

    functions = FunctionModel.list_by_project(conn, project_id)
    test_cases = TestCaseModel.list_by_project(conn, project_id)
    coverage = get_project_coverage_details(conn, project_id)
    executions = TestSuiteModel.list_executions(conn, project_id)

    ensure_directory(reports_dir)
    slug = sanitize_filename(project["name"].lower(), f"project_{project_id}")
    filename = f"testforge_{report_type}_{slug}_{project_id}.pdf"
    output_path = Path(reports_dir) / filename

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TFTitle",
        parent=styles["Heading1"],
        fontSize=19,
        leading=23,
        textColor=CHARCOAL,
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "TFSub",
        parent=styles["Normal"],
        fontSize=10,
        textColor=INK_MUTED,
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "TFSection",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=KILN_RUST,
        spaceBefore=12,
        spaceAfter=6,
    )
    cell_style = ParagraphStyle(
        "TFCell",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=CHARCOAL,
    )

    story: list[Any] = []
    story.append(Paragraph(f"TestForge QA &amp; AST Coverage Report — {project['name']}", title_style))
    story.append(
        Paragraph(
            f"Version: {project.get('version_label', 'v1.0')} | Source: {project.get('source_type', 'upload')} | Status: {project.get('status', 'analyzed').upper()}",
            sub_style,
        )
    )

    # Summary KPI table
    latest_exec = executions[0] if executions else None
    exec_label = (
        f"{latest_exec['passed_tests']}/{latest_exec['total_tests']} passed ({latest_exec['status']})"
        if latest_exec
        else "Not yet executed"
    )
    kpi_data = [
        ["Metric", "Value", "Metric", "Value"],
        [
            "Functions Analyzed",
            str(len(functions)),
            "Overall Coverage Score",
            f"{coverage.get('overall_score', 0.0)}%",
        ],
        [
            "Generated Scenarios",
            str(len(test_cases)),
            "Function / Branch Coverage",
            f"{coverage.get('function_coverage_pct', 0)}% / {coverage.get('branch_coverage_pct', 0)}%",
        ],
        [
            "Latest Pytest Execution",
            exec_label,
            "Line Coverage",
            f"{coverage.get('line_coverage_pct', 0)}%",
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[1.6 * inch, 1.8 * inch, 1.8 * inch, 1.9 * inch])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), CHARCOAL),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 1), (-1, -1), WARM_PAPER),
                ("GRID", (0, 0), (-1, -1), 0.5, HAIRLINE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(kpi_table)
    story.append(Spacer(1, 10))

    # Function Complexity Table
    story.append(Paragraph("Analyzed Functions & Radon Complexity", section_style))
    fn_rows = [["Function", "File", "CC", "Rank", "Branches", "Tests"]]
    for fn in functions[:25]:
        fn_rows.append(
            [
                Paragraph(fn["qualified_name"], cell_style),
                Paragraph(fn.get("relative_path", ""), cell_style),
                str(fn.get("cyclomatic_complexity", 1)),
                str(fn.get("complexity_rank", "A")),
                str(fn.get("branch_count", 1)),
                str(fn.get("test_count", 0)),
            ]
        )
    fn_table = Table(fn_rows, colWidths=[2.0 * inch, 2.1 * inch, 0.55 * inch, 0.6 * inch, 0.9 * inch, 0.95 * inch])
    fn_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), OLIVE_SAGE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, WARM_PAPER]),
                ("GRID", (0, 0), (-1, -1), 0.4, HAIRLINE),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(fn_table)
    story.append(Spacer(1, 10))

    # Generated Test Scenarios Table
    story.append(Paragraph("Generated Test Scenarios (Top 30)", section_style))
    tc_rows = [["Scenario Title", "Category", "Inputs", "Expected Behavior", "Status"]]
    for tc in test_cases[:30]:
        tc_rows.append(
            [
                Paragraph(tc["title"][:60], cell_style),
                tc.get("category", "positive").upper(),
                Paragraph(str(tc.get("input_display", ""))[:35], cell_style),
                Paragraph(str(tc.get("expected_behavior", ""))[:50], cell_style),
                tc.get("status", "draft").upper(),
            ]
        )
    tc_table = Table(tc_rows, colWidths=[2.0 * inch, 0.85 * inch, 1.35 * inch, 2.05 * inch, 0.85 * inch])
    tc_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), KILN_RUST),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, MUTED_STONE]),
                ("GRID", (0, 0), (-1, -1), 0.4, HAIRLINE),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tc_table)

    doc.build(story)
    file_size = output_path.stat().st_size if output_path.exists() else 0
    report_title = f"{project['name']} — TestForge PDF Summary"
    report_id = ReportModel.create(
        conn,
        project_id=project_id,
        report_type=report_type,
        title=report_title,
        file_path=str(output_path),
        file_size=file_size,
    )
    return {
        "id": report_id,
        "title": report_title,
        "file_path": str(output_path),
        "file_size": file_size,
    }


def export_scenarios_csv(conn: sqlite3.Connection, project_id: int) -> str:
    """Export all generated scenarios for a project as a clean CSV matrix."""
    cases = TestCaseModel.list_by_project(conn, project_id)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "ID",
            "Function",
            "Category",
            "Title",
            "Pytest Name",
            "Inputs",
            "Expected Behavior",
            "Priority",
            "Status",
            "Quality Score",
        ]
    )
    for tc in cases:
        writer.writerow(
            [
                tc["id"],
                tc["qualified_name"],
                tc["category"],
                tc["title"],
                tc["test_function_name"],
                tc["input_display"],
                tc["expected_behavior"],
                tc["priority"],
                tc["status"],
                tc["assertion_quality_score"],
            ]
        )
    return buf.getvalue()
