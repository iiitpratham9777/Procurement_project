.PHONY: up down logs ps migrate seed test lint fmt eval shell-api shell-db rebuild

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f --tail=200

ps:
	docker compose ps

rebuild:
	docker compose build --no-cache

migrate:
	docker compose exec api alembic upgrade head

revision:
	docker compose exec api alembic revision --autogenerate -m "$(m)"

seed:
	docker compose exec api python /app/scripts/seed/seed.py

test:
	bash scripts/dev/create_test_db.sh
	docker compose exec -T -e DATABASE_URL=postgresql+asyncpg://procurement:procurement@postgres:5432/procurement_test api pytest -q

lint:
	docker compose exec api ruff check apps/api/app apps/api/tests
	cd apps/web && pnpm lint

fmt:
	docker compose exec api ruff format apps/api/app apps/api/tests

eval:
	docker compose exec api python -m app.evals.run

shell-api:
	docker compose exec api bash

shell-db:
	docker compose exec postgres psql -U procurement -d procurement
