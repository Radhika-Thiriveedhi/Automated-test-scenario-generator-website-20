"""Security helpers: CSRF token management, HTTP security headers, and restricted env builder."""

from __future__ import annotations

import hmac
import os
import secrets
from pathlib import Path

from flask import Response, session


def generate_csrf_token() -> str:
    """Generate or retrieve session-bound CSRF token."""
    token = session.get("_tf_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_tf_csrf_token"] = token
    return token


def validate_csrf_token(submitted_token: str | None) -> bool:
    """Constant-time validation of submitted CSRF token against session token."""
    expected = session.get("_tf_csrf_token")
    if not expected or not submitted_token:
        return False
    return hmac.compare_digest(str(expected), str(submitted_token))


def apply_security_headers(response: Response) -> Response:
    """Attach defensive browser security headers to HTTP responses."""
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    response.headers.setdefault("X-Permitted-Cross-Domain-Policies", "none")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com https://cdn.jsdelivr.net; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "base-uri 'self'; "
        "frame-ancestors 'self';",
    )
    return response


def build_restricted_env(sandbox_project_dir: str | Path) -> dict[str, str]:
    """Construct a minimal, scrubbed environment for isolated Pytest subprocess runs."""
    allowed_keys = ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC", "HOME")
    env: dict[str, str] = {}
    for key in allowed_keys:
        val = os.environ.get(key)
        if val:
            env[key] = val

    env["PYTHONPATH"] = str(Path(sandbox_project_dir).resolve())
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONNOUSERSITE"] = "0"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def mark_no_store(response: Response) -> Response:
    """Disable client/proxy caching for dynamic API or security-sensitive payloads."""
    response.headers["Cache-Control"] = "no-store, max-age=0"
    return response
