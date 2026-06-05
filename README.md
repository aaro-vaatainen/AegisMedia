# AegisMedia

AegisMedia is an internal media sanitization, analysis, moderation, retention, export, deletion, and privacy-manifest service. It is designed to run as one container per project/environment so unrelated services do not accidentally mix media or metadata.

The current repo is an MVP skeleton with working local image processing for JPEG/PNG/WebP, SQLite storage, envelope-style per-user encryption for analysis records, a FastAPI internal API, a server-rendered demo UI, CLI commands, and privacy manifest generation.

## Run Locally

```powershell
python -m pip install -e ".[dev]"
copy .env.example .env
$env:AEGISMEDIA_API_KEY="dev-secret"
uvicorn aegismedia.api.main:app --reload
```

Open `http://127.0.0.1:8000/demo`.

API calls require `X-AegisMedia-API-Key: dev-secret` by default.

## Docker

```powershell
copy .env.example .env
docker compose up --build
```

The compose file binds the demo/API to `127.0.0.1:8000` for development and uses an internal Docker network. Do not expose this service directly to the public internet.

## CLI

```powershell
aegismedia process .\samples\image.jpg --flow post_image --user-id test_user --username demo
aegismedia manifest generate --config config/aegismedia.example.yaml
aegismedia manifest ai-prompt --config config/aegismedia.example.yaml
aegismedia export-user-data --user-id test_user
aegismedia request-delete-user --user-id test_user
aegismedia restore-user-data --user-id test_user --recovery-bundle .\data\recovery\test_user_recovery_marker.json
```

## MVP Scope

- Loads `config/aegismedia.example.yaml`.
- Stores originals in private local storage.
- Extracts basic metadata, EXIF fields, perceptual hash, duplicate hash, and regex findings.
- Re-encodes cleaned public outputs as WebP variants.
- Applies visible watermarking where configured.
- Encrypts module findings and collected metadata per user.
- Generates `privacy_manifest.json`, `privacy_summary.md`, data inventory CSV, AI privacy prompt, and retention report.
- Supports demo user export and deletion-pending/finalize flows.

Stubs exist for HEIC support, QR detection dependency wiring, OCR, NSFW classification, AI-image detection, forensic watermarking, PDF sanitization, external moderation, async workers, S3-compatible storage, and PostgreSQL.
