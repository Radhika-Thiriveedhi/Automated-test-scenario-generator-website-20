# TestForge Security Architecture

- **HTTP Response Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Cross-Origin-Opener-Policy: same-origin`, `Permissions-Policy`, strict `Content-Security-Policy`, and `Cache-Control: no-store` on `/api/*` payloads.
- **CSRF Protection:** Constant-time token validation via `hmac.compare_digest` on mutating requests.
- **DOM Safety:** Zero `.innerHTML`, `.outerHTML`, or dynamic `eval()` calls across JS templates/scripts.
- **Upload & Sandbox Isolation:** Extension allowlists, decompression byte/file ceilings, ZipSlip path checks, `ast.literal_eval`-only parsing, and scrubbed environment variables in `build_restricted_env()`.

## Deployment Secret Key
Set `TESTFORGE_SECRET_KEY` in production environments (`Config.has_custom_secret()`).
