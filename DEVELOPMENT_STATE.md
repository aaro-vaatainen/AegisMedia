# AegisMedia Development State

## Current Architecture

- Python package: `aegismedia`.
- Core engine: `FlowEngine` runs configured modules through `ModuleRegistry`.
- Config: Pydantic v2 schemas load `config/aegismedia.example.yaml`.
- API: FastAPI internal routes under `/v1/*`; demo routes under `/demo`.
- Storage: local filesystem adapter with private originals and cleaned outputs separated.
- Database: SQLite MVP tables for media, outputs, analysis, user keys, audit events, and review items.
- Crypto: dev envelope model with a master Fernet key wrapping per-user Fernet keys.
- Privacy: manifest, summary, AI prompt, CSV inventory, and retention report generated from config.

## Completed MVP Modules

- `mime_validate`
- `metadata_extract`
- `exif_extract`
- `sanitize_raster`
- `exif_strip`
- `perceptual_hash`
- `duplicate_hash`
- `regex_detector`
- `risk_scoring`
- Output generator for resize, crop/cover, letterbox, WebP conversion, blur placeholder, and visible watermarking.

## Stub Modules

- `qr_detect`
- `ocr_stub`
- `nsfw_classifier_stub`
- `ai_image_detector_stub`
- `forensic_watermark_stub`
- `metadata_watermark`
- `pdf_sanitize_stub`
- `pdf_metadata_extract_stub`
- `external_moderation_service_stub`

## Known Limitations

- HEIC is allowed in example config but rejected until a decoding dependency is installed and wired.
- QR detection is currently skipped with a warning.
- Async mode is represented in config but processing runs synchronously in the MVP.
- Deletion recovery bundle is a demo marker, not production-grade user-held key recovery.
- Destroying user keys is labeled crypto-shredding; it is not claimed as physical deletion if blobs remain.
- No PostgreSQL, S3-compatible storage, KMS/Vault, or external analytics implementation yet.
- Demo routes are for local/internal use and do not implement admin authentication.

## Commands

```powershell
python -m pip install -e ".[dev]"
uvicorn aegismedia.api.main:app --reload
aegismedia manifest generate --config config/aegismedia.example.yaml
pytest
```

## Privacy/Security Assumptions

- API must remain internal-only by deployment design.
- Public services should never receive original storage refs.
- Exact GPS and EXIF fields must not be logged in normal operational logs.
- Every stored metadata field must be declared in flow `metadata_policy.fields`.
