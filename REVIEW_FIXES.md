# Review fixes (runtime-verified)

Verified on Postgres 16 + pgvector + Redis: `alembic upgrade head`, seed, API boot,
`pytest` (26 passed), `python -m app.evals.run` (20/20), `tsc --noEmit`, `next build`.
Walked end-to-end over HTTP: login -> PR -> upload -> workflow -> approval -> draft PO -> finalize.

## Fixed
1. alembic/versions/0001_initial.py: stray `Tests` line; enums created twice (now `postgresql.ENUM(create_type=False)`).
2. scripts/dev/create_test_db.sh: pasted chat text removed.
3. tests/security/test_cross_tenant.py: pasted conftest removed; applied to tests/conftest.py.
4. pyproject.toml: `pydantic[email]`; pytest-asyncio loop scopes set to session.
5. models/workflow.py: `func.text` -> `text` (partial unique index).
6. db/session.py: tenant GUC hook used the session inside `after_begin` (500 on every authed request); now uses the hook's connection and applies per transaction.
7. schemas/auth.py, schemas/supplier.py: no strict EmailStr on login/output (`.test`/`.example` seed emails were rejected).
8. workflows/runner.py: human_approval pause never created an Approval row; now creates one and moves PR to PENDING_APPROVAL.
9. api/v1/purchase_requests.py: added `GET /purchase-requests` (frontend needs it).
10. scripts/seed/seed.py: added supplier "Acme Corp" (mock provider's fixed extraction result).
11. web: stray prose removed from settings/page.tsx and lib/types.ts; app/layout.tsx replacement applied; typed observability page.

## Known open issues
- Login vs RLS: `users` has FORCE RLS but login queries it with no tenant set. With a superuser
  (compose default) RLS is bypassed entirely; with a normal role login finds no users.
  Fix: run the app as a non-superuser role + a SECURITY DEFINER login-lookup function.
- Extracted quotations are never persisted to `quotations` (only workflow state).
- Mock AI ignores document text; supplier match is exact-name only; delivery_days hardcoded to 7.
- Seed has no policy chunks/quotations; fewer POs than documented.
- Tests use create_all and a superuser, so RLS/migrations aren't covered by them.
- Docker image builds and the Celery worker were not exercised.
