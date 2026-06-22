.PHONY: help install dev test lint format typecheck migrate up down logs reset

help:
	@echo "Targets:"
	@echo "  install    sync deps via uv"
	@echo "  dev        run the FastAPI dev server with reload"
	@echo "  test       run pytest"
	@echo "  lint       ruff check + format check"
	@echo "  format     ruff format + lint --fix"
	@echo "  typecheck  mypy on src/ and tests/"
	@echo "  migrate    apply alembic migrations to head"
	@echo "  up         start docker-compose services (postgres + minio)"
	@echo "  down       stop docker-compose services"
	@echo "  logs       tail docker-compose logs"
	@echo "  reset      stop services and remove volumes (DESTRUCTIVE)"

install:
	uv sync

dev:
	uv run uvicorn minkowski.main:app --reload --host 0.0.0.0 --port 8000

test:
	uv run pytest

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff format .
	uv run ruff check --fix .

typecheck:
	uv run mypy

migrate:
	uv run alembic upgrade head

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

reset:
	docker compose down -v
