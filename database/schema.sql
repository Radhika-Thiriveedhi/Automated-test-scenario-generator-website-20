-- TestForge SQLite Schema
-- 12 normalized core tables supporting static AST analysis, test scenario generation,
-- isolated execution tracking, coverage metrics, recommendations, history, and PDF reports.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    source_type TEXT NOT NULL DEFAULT 'upload_py',
    root_path TEXT NOT NULL DEFAULT '',
    version_label TEXT NOT NULL DEFAULT 'v1.0',
    status TEXT NOT NULL DEFAULT 'created',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS project_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    relative_path TEXT NOT NULL,
    file_name TEXT NOT NULL,
    size_bytes INTEGER NOT NULL DEFAULT 0,
    line_count INTEGER NOT NULL DEFAULT 0,
    sha256_hash TEXT NOT NULL DEFAULT '',
    imports_json TEXT NOT NULL DEFAULT '[]',
    syntax_valid INTEGER NOT NULL DEFAULT 1,
    syntax_error TEXT DEFAULT '',
    is_test_file INTEGER NOT NULL DEFAULT 0,
    scanned_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS classes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    file_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    base_classes_json TEXT NOT NULL DEFAULT '[]',
    decorators_json TEXT NOT NULL DEFAULT '[]',
    docstring TEXT DEFAULT '',
    line_start INTEGER NOT NULL DEFAULT 1,
    line_end INTEGER NOT NULL DEFAULT 1,
    method_count INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (file_id) REFERENCES project_files(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS functions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    file_id INTEGER NOT NULL,
    class_id INTEGER,
    name TEXT NOT NULL,
    qualified_name TEXT NOT NULL,
    is_method INTEGER NOT NULL DEFAULT 0,
    is_async INTEGER NOT NULL DEFAULT 0,
    decorators_json TEXT NOT NULL DEFAULT '[]',
    return_annotation TEXT DEFAULT '',
    inferred_return_type TEXT DEFAULT 'Any',
    docstring TEXT DEFAULT '',
    line_start INTEGER NOT NULL DEFAULT 1,
    line_end INTEGER NOT NULL DEFAULT 1,
    source_snippet TEXT NOT NULL DEFAULT '',
    cyclomatic_complexity INTEGER NOT NULL DEFAULT 1,
    complexity_rank TEXT NOT NULL DEFAULT 'A',
    maintainability_index REAL NOT NULL DEFAULT 100.0,
    loc INTEGER NOT NULL DEFAULT 1,
    condition_count INTEGER NOT NULL DEFAULT 0,
    branch_count INTEGER NOT NULL DEFAULT 1,
    loop_count INTEGER NOT NULL DEFAULT 0,
    exception_count INTEGER NOT NULL DEFAULT 0,
    risk_level TEXT NOT NULL DEFAULT 'Low',
    conditions_json TEXT NOT NULL DEFAULT '[]',
    branches_json TEXT NOT NULL DEFAULT '[]',
    loops_json TEXT NOT NULL DEFAULT '[]',
    exceptions_json TEXT NOT NULL DEFAULT '[]',
    boundaries_json TEXT NOT NULL DEFAULT '[]',
    returns_json TEXT NOT NULL DEFAULT '[]',
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (file_id) REFERENCES project_files(id) ON DELETE CASCADE,
    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS parameters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    function_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0,
    kind TEXT NOT NULL DEFAULT 'positional',
    type_annotation TEXT DEFAULT '',
    inferred_type TEXT NOT NULL DEFAULT 'any',
    has_default INTEGER NOT NULL DEFAULT 0,
    default_value TEXT DEFAULT '',
    constraints_json TEXT NOT NULL DEFAULT '[]',
    FOREIGN KEY (function_id) REFERENCES functions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS test_suites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    file_path TEXT NOT NULL DEFAULT '',
    framework TEXT NOT NULL DEFAULT 'pytest',
    scenario_count INTEGER NOT NULL DEFAULT 0,
    approved_count INTEGER NOT NULL DEFAULT 0,
    code_preview TEXT NOT NULL DEFAULT '',
    generated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS test_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    function_id INTEGER NOT NULL,
    suite_id INTEGER,
    title TEXT NOT NULL,
    test_function_name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'positive',
    input_args_json TEXT NOT NULL DEFAULT '[]',
    input_kwargs_json TEXT NOT NULL DEFAULT '{}',
    input_display TEXT NOT NULL DEFAULT '',
    expected_behavior TEXT NOT NULL DEFAULT '',
    expected_value TEXT DEFAULT '',
    expected_exception TEXT DEFAULT '',
    actual_behavior_note TEXT DEFAULT '',
    assertion_code TEXT NOT NULL DEFAULT '',
    assertion_quality_score INTEGER NOT NULL DEFAULT 80,
    priority TEXT NOT NULL DEFAULT 'medium',
    status TEXT NOT NULL DEFAULT 'draft',
    covered_branches_json TEXT NOT NULL DEFAULT '[]',
    is_duplicate INTEGER NOT NULL DEFAULT 0,
    duplicate_of_id INTEGER,
    rationale TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (function_id) REFERENCES functions(id) ON DELETE CASCADE,
    FOREIGN KEY (suite_id) REFERENCES test_suites(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS test_executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    suite_id INTEGER,
    run_label TEXT NOT NULL DEFAULT 'Pytest Run',
    status TEXT NOT NULL DEFAULT 'passed',
    total_tests INTEGER NOT NULL DEFAULT 0,
    passed_tests INTEGER NOT NULL DEFAULT 0,
    failed_tests INTEGER NOT NULL DEFAULT 0,
    skipped_tests INTEGER NOT NULL DEFAULT 0,
    error_tests INTEGER NOT NULL DEFAULT 0,
    duration_seconds REAL NOT NULL DEFAULT 0.0,
    raw_output TEXT NOT NULL DEFAULT '',
    results_json TEXT NOT NULL DEFAULT '[]',
    executed_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (suite_id) REFERENCES test_suites(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS coverage_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    total_functions INTEGER NOT NULL DEFAULT 0,
    tested_functions INTEGER NOT NULL DEFAULT 0,
    function_coverage_pct REAL NOT NULL DEFAULT 0.0,
    total_branches INTEGER NOT NULL DEFAULT 0,
    covered_branches INTEGER NOT NULL DEFAULT 0,
    branch_coverage_pct REAL NOT NULL DEFAULT 0.0,
    total_lines INTEGER NOT NULL DEFAULT 0,
    covered_lines INTEGER NOT NULL DEFAULT 0,
    line_coverage_pct REAL NOT NULL DEFAULT 0.0,
    overall_score REAL NOT NULL DEFAULT 0.0,
    details_json TEXT NOT NULL DEFAULT '{}',
    calculated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS recommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    function_id INTEGER,
    category TEXT NOT NULL DEFAULT 'missing_test',
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    suggested_input TEXT DEFAULT '',
    suggested_expected TEXT DEFAULT '',
    priority_score INTEGER NOT NULL DEFAULT 50,
    priority_label TEXT NOT NULL DEFAULT 'medium',
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (function_id) REFERENCES functions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS analysis_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    version_tag TEXT NOT NULL DEFAULT 'v1.0',
    files_scanned INTEGER NOT NULL DEFAULT 0,
    functions_found INTEGER NOT NULL DEFAULT 0,
    classes_found INTEGER NOT NULL DEFAULT 0,
    branches_found INTEGER NOT NULL DEFAULT 0,
    scenarios_generated INTEGER NOT NULL DEFAULT 0,
    avg_complexity REAL NOT NULL DEFAULT 1.0,
    coverage_pct REAL NOT NULL DEFAULT 0.0,
    snapshot_json TEXT NOT NULL DEFAULT '{}',
    summary_note TEXT DEFAULT '',
    analyzed_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    report_type TEXT NOT NULL DEFAULT 'executive_pdf',
    title TEXT NOT NULL,
    file_path TEXT NOT NULL,
    file_size INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_files_project ON project_files(project_id);
CREATE INDEX IF NOT EXISTS idx_classes_project ON classes(project_id);
CREATE INDEX IF NOT EXISTS idx_functions_project ON functions(project_id);
CREATE INDEX IF NOT EXISTS idx_functions_file ON functions(file_id);
CREATE INDEX IF NOT EXISTS idx_parameters_function ON parameters(function_id);
CREATE INDEX IF NOT EXISTS idx_test_cases_project ON test_cases(project_id);
CREATE INDEX IF NOT EXISTS idx_test_cases_function ON test_cases(function_id);
CREATE INDEX IF NOT EXISTS idx_executions_project ON test_executions(project_id);
CREATE INDEX IF NOT EXISTS idx_coverage_project ON coverage_results(project_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_project ON recommendations(project_id);
CREATE INDEX IF NOT EXISTS idx_history_project ON analysis_history(project_id);
CREATE INDEX IF NOT EXISTS idx_reports_project ON reports(project_id);
