"""Secure ZIP archive validation and extraction against traversal and zip bombs."""

from __future__ import annotations

import zipfile
from pathlib import Path, PurePosixPath

from utils.constants import EXCLUDED_DIRS, MAX_ZIP_RATIO


class ZipExtractionError(ValueError):
    """Raised when an uploaded ZIP fails safety or structural validation."""


def validate_and_extract_zip(
    zip_path: str | Path,
    dest_dir: str | Path,
    max_total_bytes: int = 32 * 1024 * 1024,
    max_files: int = 300,
) -> list[Path]:
    """Safely extract a ZIP archive into dest_dir and return extracted file paths."""
    src = Path(zip_path)
    dst = Path(dest_dir).resolve()
    dst.mkdir(parents=True, exist_ok=True)

    if not zipfile.is_zipfile(src):
        raise ZipExtractionError("Uploaded archive is not a valid ZIP file.")

    extracted_files: list[Path] = []
    total_uncompressed = 0

    with zipfile.ZipFile(src, "r") as zf:
        infos = zf.infolist()
        if len(infos) > max_files:
            raise ZipExtractionError(f"ZIP contains {len(infos)} entries, exceeding cap of {max_files}.")

        for info in infos:
            if info.is_dir():
                continue

            # Reject symlinks stored in UNIX mode bits
            unix_mode = (info.external_attr >> 16) & 0o170000
            if unix_mode == 0o120000:
                raise ZipExtractionError(f"Symbolic link '{info.filename}' is not allowed inside ZIP uploads.")

            normalized = info.filename.replace("\\", "/")
            posix_parts = PurePosixPath(normalized).parts
            if (
                not posix_parts
                or normalized.startswith("/")
                or ".." in posix_parts
                or (":" in posix_parts[0])
            ):
                raise ZipExtractionError(f"Unsafe archive entry path detected: '{info.filename}'.")

            if any(part in EXCLUDED_DIRS for part in posix_parts):
                continue

            if info.file_size < 0:
                raise ZipExtractionError("Invalid negative file size inside archive.")

            if info.compress_size > 0 and (info.file_size / info.compress_size) > MAX_ZIP_RATIO:
                if info.file_size > 1024 * 1024:
                    raise ZipExtractionError(f"Suspicious compression ratio in '{info.filename}'.")

            total_uncompressed += info.file_size
            if total_uncompressed > max_total_bytes:
                raise ZipExtractionError("Extracted archive exceeds maximum allowed uncompressed size.")

            target_path = (dst / Path(*posix_parts)).resolve()
            if not str(target_path).startswith(str(dst)):
                raise ZipExtractionError(f"Path traversal blocked for '{info.filename}'.")

            target_path.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as member_stream, target_path.open("wb") as out_stream:
                written = 0
                while True:
                    chunk = member_stream.read(65536)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > max_total_bytes:
                        raise ZipExtractionError("Archive stream exceeded safe size limit.")
                    out_stream.write(chunk)

            extracted_files.append(target_path)

    return extracted_files
