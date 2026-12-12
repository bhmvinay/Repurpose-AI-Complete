.PHONY: up down build logs migrate revision seed shell test lint

up:
	docker compose up -d --build

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f api worker

migrate:
	docker compose exec api alembic upgrade head

revision:
	docker compose exec api alembic revision --autogenerate -m "$(m)"

seed:
	docker compose exec api python scripts/seed_data.py

shell:
	docker compose exec api /bin/bash

test:
	docker compose exec api pytest -v --cov=app

lint:
	docker compose exec api ruff check app
