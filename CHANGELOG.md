# Changelog

## [0.1.0] - 2026-11-29

### Added

- User registration with email normalization, password hashing, duplicate-email handling, and input validation.
- Login with signed bearer access tokens, plus authenticated current-user lookup.
- Authenticated conversation creation, listing, detail lookup, and soft deletion.
- Message storage and history retrieval, with a deterministic echo response.
- PostgreSQL persistence and Alembic migrations.
- `/health` endpoint.
- GitHub Actions CI for Ruff and pytest with PostgreSQL 16.

### Not included

- Logout or token revocation.
- LLM-backed responses, streaming, file uploads, vector search, OCR, S3 storage, sharing, real-time updates, or email verification.
