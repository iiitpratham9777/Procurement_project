# Assembly and verification notes

This repository was assembled from the supplied Phase 0–18 code material.

## Changes made while arranging the supplied code

1. Split the supplied monolithic text into the repository's file structure.
2. Applied the documented replacement snippets, including the Alembic environment and frontend layout.
3. Added the documented `0002_idempotency` migration.
4. Registered all API routers described by the supplied phase instructions.
5. Added the documented `/api/v1/workflows/by-pr/{pr_id}` helper endpoint used by the frontend.
6. Updated the Docker API image so the source is copied before editable installation; the original ordering would attempt installation before the package source existed.
7. Added the isolated test-database target described in the supplied development instructions.
8. Removed prose/instruction text that had been interleaved with code while preserving the actual implementation snippets.
9. Updated the root README to describe the assembled repository and its run flow.

## Local static verification performed

- 105 Python files parsed successfully with Python AST validation.
- JSON files parsed successfully.
- Docker Compose YAML and GitHub Actions YAML parsed successfully.
- Local TypeScript imports were checked against the generated repository paths.
- Backend `app.*` imports were checked against repository modules.
- 148 repository files are present.

## Runtime verification

Docker is required for the actual database/Redis/API/frontend integration run. Docker was not available in the current execution environment, so `docker compose up`, migrations, seed execution, frontend build and integration tests could not be executed here.

Run the following on a machine with Docker:

```bash
cp .env.example .env
make up
make migrate
make seed
make test
```

Then verify:

```text
http://localhost:3000
http://localhost:8000/docs
http://localhost:8000/health
```
