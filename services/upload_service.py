"""Upload, safe ZIP extraction, and inline code snippet ingestion service."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

from werkzeug.datastructures import FileStorage

from models.project_model import ProjectModel
from utils.file_handler import ensure_directory, sanitize_filename, write_text_safe
from utils.validators import validate_allowed_upload
from utils.zip_extractor import ZipExtractionError, validate_and_extract_zip


def ingest_uploaded_file(
    conn: sqlite3.Connection,
    project_id: int,
    file_storage: FileStorage,
    upload_dir: Path,
    extracted_dir: Path,
    allowed_extensions: set[str],
    max_extracted_bytes: int = 32 * 1024 * 1024,
    max_extracted_files: int = 300,
) -> tuple[bool, str]:
    """Save an uploaded .py or .zip archive safely and prepare its extracted source directory."""
    raw_name = file_storage.filename or ""
    ok, ext_or_msg = validate_allowed_upload(raw_name, allowed_extensions)
    if not ok:
        return False, ext_or_msg

    ensure_directory(upload_dir)
    ensure_directory(extracted_dir)

    safe_name = sanitize_filename(raw_name, "source.py")
    saved_upload = upload_dir / f"proj_{project_id}_{safe_name}"
    file_storage.save(str(saved_upload))

    project_extract_dir = extracted_dir / f"project_{project_id}"
    if project_extract_dir.exists():
        shutil.rmtree(project_extract_dir, ignore_errors=True)
    ensure_directory(project_extract_dir)

    if ext_or_msg == ".py":
        dest_py = project_extract_dir / safe_name
        shutil.copy2(saved_upload, dest_py)
        ProjectModel.update_status(conn, project_id, "uploaded", root_path=str(project_extract_dir))
        return True, f"Uploaded Python module '{safe_name}'."

    try:
        extracted = validate_and_extract_zip(
            saved_upload,
            project_extract_dir,
            max_total_bytes=max_extracted_bytes,
            max_files=max_extracted_files,
        )
    except ZipExtractionError as exc:
        shutil.rmtree(project_extract_dir, ignore_errors=True)
        return False, str(exc)

    py_count = sum(1 for p in extracted if p.suffix.lower() == ".py")
    if py_count == 0:
        return False, "Archive extracted cleanly, but no .py source files were found inside."

    ProjectModel.update_status(conn, project_id, "uploaded", root_path=str(project_extract_dir))
    return True, f"Extracted {py_count} Python source file(s) safely."


def ingest_code_snippet(
    conn: sqlite3.Connection,
    project_id: int,
    filename: str,
    source_code: str,
    extracted_dir: Path,
) -> tuple[bool, str]:
    """Write an inline Python source snippet into the project's workspace without executing it."""
    if not (source_code or "").strip():
        return False, "Source code snippet cannot be empty."

    safe_name = sanitize_filename(filename or "snippet.py", "snippet.py")
    if not safe_name.endswith(".py"):
        safe_name = f"{safe_name}.py"

    project_extract_dir = extracted_dir / f"project_{project_id}"
    ensure_directory(project_extract_dir)
    dest = project_extract_dir / safe_name
    write_text_safe(dest, source_code)
    ProjectModel.update_status(conn, project_id, "uploaded", root_path=str(project_extract_dir))
    return True, f"Saved Python module '{safe_name}' for AST analysis."
