.PHONY: install voice db index eval eval-answers dev dev-vectors dev-backend dev-frontend test test-backend test-frontend

install:
	cd backend && uv sync
	cd frontend && npm install
	$(MAKE) voice

# Downloads the files for asking by voice, about 37 MB. They run in the browser. Safe to run again.
voice:
	cd frontend && node scripts/get-voice.mjs

# Creates or updates the database, the made-up company and the demo logins. Safe to run again.
db:
	cd backend && uv run python -m app.seeders.company

# Makes published policies searchable by meaning. Needs Chroma, so `make dev` runs it too.
index:
	cd backend && uv run python -m app.ai.rag.embedding.reindex

# Scores policy search with 40 questions and a judge. Calls real models, so it costs a little.
# Another search: make eval MODE=semantic (or keyword, metadata)
eval:
	cd backend && uv run python -m app.ai.evals.score_search --mode $(or $(MODE),hybrid)

# Scores the assistant's answers to the same questions. Calls real models, so it costs a little.
eval-answers:
	cd backend && uv run python -m app.ai.evals.score_answers

# Updates the database, then starts all three parts. Press Ctrl+C to stop them.
dev: db
	$(MAKE) -j3 dev-vectors dev-backend dev-frontend

# Chroma, the vector database. Only this computer can reach it.
dev-vectors:
	cd backend && ANONYMIZED_TELEMETRY=False uv run chroma run --path chroma --host localhost --port 8001

dev-backend: index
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
