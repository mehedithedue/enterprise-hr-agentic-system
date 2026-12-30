.PHONY: install db dev dev-backend dev-frontend test

install:
	cd backend && uv sync
	cd frontend && npm install

# Creates or updates the database and adds the made-up company. Safe to run again.
db:
	cd backend && uv run python -m app.seed

# Starts both parts. Press Ctrl+C to stop them.
dev:
	$(MAKE) -j2 dev-backend dev-frontend

dev-backend:
	cd backend && uv run uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

test:
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run pytest -q
	cd frontend && npm run typecheck
