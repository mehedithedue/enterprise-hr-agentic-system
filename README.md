# Enterprise HR Agentic System

An HR assistant that answers policy questions with sources, looks up your own records, and prepares leave requests. **People keep every decision:** the assistant has no way to approve anything.

> **Status:** step 2 of 18 is under way. The rules and API contracts are written, the database holds a made-up company of 12 people, and a basic web app and API run. There is no sign-in or assistant yet.

This is a learning project with made-up data only. Don't use it with real employee information.

## What makes it interesting

- **The AI layer is built twice**, in plain Python and then in LangGraph, with the same tests and scores for both.
- **Permissions are ordinary code.** The model never says who you are or what you may see.
- **Every important action is audited**, including refused ones.

## Run it

You need [uv](https://docs.astral.sh/uv/), Node 22.12 or later, and `make`. `uv` installs Python 3.13 for you.

```bash
make install
make db      # creates backend/hr.db with made-up people; safe to run again
make dev     # then open http://localhost:5173
make test    # tests, code style and type checks
```

No API key is needed yet. From step 6, copy `.env.example` to `.env` and add yours.

## Documents

| Read | For |
|---|---|
| [docs/RULES.md](docs/RULES.md) | Who may do what, leave statuses, and the test for each business rule |
| [docs/API.md](docs/API.md) | Routes, fields and errors |
| [docs/DESIGN.md](docs/DESIGN.md) | How the screens should look and read |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Technology choices and leave rules |
| [docs/PLAN.md](docs/PLAN.md) and [docs/TASKS.md](docs/TASKS.md) | The 18 steps and their tasks |
| [GLOSSARY.md](GLOSSARY.md) | What our words mean |
| [AGENTS.md](AGENTS.md) | Rules for AI coding agents working here |
