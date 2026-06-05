# Security Model

AegisMedia is internal-only by default. It is not a public upload API.

Default expectations:

- Run one instance per project/environment.
- Bind API inside a private Docker network or to local loopback in development.
- Require `X-AegisMedia-API-Key` for `/v1/*` API routes.
- Never serve original files publicly.
- Store originals in private quarantine storage.
- Generate public outputs only from sanitized/re-encoded media.
- Redact exact GPS/EXIF from operational logs.
- Audit review and privacy actions.

The demo UI is for local development and should not be exposed as an admin surface in production.
