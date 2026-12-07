#!/usr/bin/env bash
# Idempotent: creates procurement_test database for pytest.
set -euo pipefail
docker compose exec -T postgres psql -U procurement -d procurement <<'SQL'
SELECT 'CREATE DATABASE procurement_test'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'procurement_test')\gexec
SQL
docker compose exec -T postgres psql -U procurement -d procurement_test -v ON_ERROR_STOP=1 \
  -c "CREATE EXTENSION IF NOT EXISTS vector; CREATE EXTENSION IF NOT EXISTS pgcrypto;"
