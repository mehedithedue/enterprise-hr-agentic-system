# Enterprise HR Agentic System

An HR assistant that answers policy questions with sources, looks up your own records, and prepares leave requests. **People keep every decision:** the assistant has no way to approve anything.

> **Status:** step 3 of 18 is done. Step 4 has started: you can sign in, change your contact details, see your leave balance and payroll, ask for leave, approve or reject it as the approver, send HR a ticket, read and search policies and their PDFs, and manage accounts as the system administrator. Permissions and the audit history work underneath. There is no assistant yet.

This is a learning project with made-up data only. Don't use it with real employee information.

## What makes it interesting

- **The AI layer is built twice**, in plain Python and then in LangGraph, with the same tests and scores for both.
- **Permissions are ordinary code.** The model never says who you are or what you may see.
- **Every important action is audited**, including refused ones.

## Run it

You need [uv](https://docs.astral.sh/uv/), Node 22.12 or later, and `make`. `uv` installs Python 3.13 for you.

```bash
make install
make dev     # sets up the database, then open http://localhost:5173
make test    # tests, code style and type checks
```

### Sign in

Everyone's password is `hr-demo-2026`. The sign-in page lists these accounts too: choose one and it fills in the form.

| Email | Role | Sees |
|---|---|---|
| `sara@example.com` | Employee | Own profile, leave, payroll and tickets |
| `omar@example.com` | Employee | The same for their own records |
| `maya@example.com` | Manager | The same for their own records, and leave to approve |
| `hana@example.com` | HR administrator | The same for their own records, leave to approve, everyone's tickets, adding policies, and changing who reads them |
| `alex@example.com` | System administrator | The same for their own records, accounts, and changing who reads a policy |

The password is public because the people are made up, so don't put this app on the internet with these accounts. If you change one of these passwords, `make db` or `make dev` puts it back.

No API key is needed yet. From step 6, copy `.env.example` to `.env` and add yours.

## Documents

| Read | For |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the app works today, without reading the code |
| [docs/RULES.md](docs/RULES.md) | Who may do what, leave statuses, and the test for each business rule |
| [docs/API.md](docs/API.md) | Routes, fields and errors |
| [docs/DESIGN.md](docs/DESIGN.md) | How the screens should look and read |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Technology choices and leave rules |
| [docs/PLAN.md](docs/PLAN.md) and [docs/TASKS.md](docs/TASKS.md) | The 18 steps and their tasks |
| [GLOSSARY.md](GLOSSARY.md) | What our words mean |
| [AGENTS.md](AGENTS.md) | Rules for AI coding agents working here |
