# Security

## Authentication
- Argon2id password hashing (`passlib`).
- JWT (HS256) with short TTL (15 min default). Secret from env, ≥32 bytes.
- `Authorization: Bearer <jwt>` required for all non-`/auth/login` endpoints.

## Authorization
- RBAC matrix in `app/security/rbac.py` — five roles, explicit permissions.
- Every router uses `Depends(require(Permission.X))`.
- No endpoint trusts a body `organization_id`.

## Tenant isolation
- JWT claims → `TenantContext`.
- Repository base class always scopes queries.
- Postgres RLS `FORCE` on all tenant tables.
- Vector search: org filter + RLS both required.

## Uploaded documents
- MIME check against allowlist (pdf, txt, md).
- Size cap (`MAX_UPLOAD_MB`, default 10).
- Parsed as **data** only — never executed, never `eval`'d.
- Contents treated as untrusted in every prompt with an explicit system instruction.
- Post-extraction schema validation; sanitizer strips items that disagree
  with deterministic recalculation beyond tolerance.

## AI
- All outputs schema-validated via Pydantic.
- Recommendation must match deterministic argmax or is overridden.
- AI cannot call mutating tools (tools registry has no "create PO" — only "draft").
- AI can never finalize a PO: PO_FINALIZE permission is only held by `APPROVER`; no "AI" role exists.

## Logging
- Structured JSON via structlog.
- `_scrub` processor redacts keys matching `password|token|content|text|body|excerpt`.
- Audit log excludes document content and secrets.

## Secrets
- `.env` never committed (`.gitignore`).
- `.env.example` documents required variables without values.
