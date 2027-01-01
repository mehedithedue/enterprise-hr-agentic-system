# Enterprise HR Agentic System

An HR assistant that answers policy questions with sources, looks up your own records, and prepares leave requests. **People keep every decision:** the assistant has no way to approve anything.

> **Status:** steps 1 to 5 of 18 are done, and step 6 is half done. The HR app works without AI: leave from request to decision, payroll, policies as PDFs, support tickets, notifications, accounts and the audit history, all behind one set of permissions. Policies can be searched by meaning, by words and by title or policy ID. Next come the 40 questions that measure that search.

This is a learning project with made-up data only. Don't use it with real employee information.

## What makes it interesting

- **The AI layer is built twice**, in plain Python and then in LangGraph, with the same tests and scores for both.
- **Permissions are ordinary code.** The model never says who you are or what you may see.
- **Every important action is audited**, including refused ones.

## Run it

You need [uv](https://docs.astral.sh/uv/), Node 22.12 or later, `make`, and an API key from OpenAI or [another provider](#use-another-ai-provider). `uv` installs Python 3.13 for you.

```bash
cp .env.example .env   # then add your OPENAI_API_KEY
make install
make dev     # sets up the database and starts Chroma, the API and the screens. Open http://localhost:5173
make test    # tests, code style and type checks
```

### Sign in

Everyone's password is `hr-demo-2026`. The sign-in page lists these accounts too: choose one and it fills in the form.

| Email | Role | Sees |
|---|---|---|
| `sara@example.com` | Employee | Own profile, leave, payroll and tickets |
| `omar@example.com` | Employee | The same for their own records |
| `maya@example.com` | Manager | The same for their own records, leave to approve, and the team's leave |
| `hana@example.com` | HR administrator | The same for their own records, everyone's leave and tickets, adding policies, changing who reads them, and the audit history |
| `alex@example.com` | System administrator | The same for their own records, accounts and their audit history, and changing who reads a policy |

The password is public because the people are made up, so don't put this app on the internet with these accounts. If you change one of these passwords, `make db` or `make dev` puts it back.

The key is for policy search. Without one, the app stops and says so. The tests never use it.

### Use another AI provider

Set the model and that provider's key in `.env`, then restart `make dev`:

```bash
EMBEDDING_MODEL=gemini:gemini-embedding-001
GEMINI_API_KEY=...
```

Gemini, Groq, OpenAI and xAI are known. For another one that accepts OpenAI-style requests, add its address and key name in `backend/app/settings.py`. No other file changes. Only OpenAI has been tried with a real key so far.

## Documents

| Read | For |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the app works today, without reading the code |
| [docs/RULES.md](docs/RULES.md) | Who may do what, leave statuses, and the test for each business rule |
| [docs/API.md](docs/API.md) | Routes, fields and errors |
| [docs/TESTING.md](docs/TESTING.md) | Checking the app by hand, and a 5-minute demo |
| [docs/DESIGN.md](docs/DESIGN.md) | How the screens should look and read |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Technology choices and leave rules |
| [docs/PLAN.md](docs/PLAN.md) and [docs/TASKS.md](docs/TASKS.md) | The 18 steps and their tasks |
| [GLOSSARY.md](GLOSSARY.md) | What our words mean |
| [AGENTS.md](AGENTS.md) | Rules for AI coding agents working here |
