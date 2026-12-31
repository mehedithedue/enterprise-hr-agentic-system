.PHONY: install db dev dev-backend dev-frontend test test-backend test-frontend

install:
	cd backend && uv sync
	cd frontend && npm install

# Creates or updates the database, the made-up company and the demo logins. Safe to run again.
db:
	cd backend && uv run python -m app.seeders.company

# Updates the database, then starts both parts. Press Ctrl+C to stop them.
dev: db
	$(MAKE) -j2 dev-backend dev-frontend

dev-backend:
	cd backend && uv run uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

# Runs every check, backend and frontend at the same time.
test:
	$(MAKE) -j2 test-backend test-frontend

test-backend:
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run pytest -q

test-frontend:
	cd frontend && npm run typecheck && npm test
