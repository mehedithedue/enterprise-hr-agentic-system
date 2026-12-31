# Decisions

The course specification describes what the system should do and leaves the technical design to you. This file records the choices.

**Status:** everything here is decided. If you change a choice, update the related task.

## Technology

| Topic | Choice | Why | Status |
|---|---|---|---|
| Database | SQLite, moving to PostgreSQL or Supabase later | Nothing to install or host while learning | Decided |
| Database code | SQLAlchemy and Alembic | The same models and migrations can target both databases | Decided |
| Backend | Python 3.13, FastAPI | Typed, quick to test, and works well with streaming. `uv` installs the right Python. | Decided |
| HR services | One class per area, created with the session and the signed-in person | Screens, assistant tools and the MCP server share the same rules, and no caller can name another user. See [PLAN.md](PLAN.md#service-classes) | Decided |
| Assistant | Plain Python first, then LangChain and LangGraph | Shows what the framework does for us. See [ADR 0001](adr/0001-build-the-ai-layer-twice.md) | Decided |
| Language model | OpenAI, called directly | Fewer layers while learning. The model name is a setting | Decided |
| Adding policies | HR uploads a PDF and chooses who can read it | The permission is saved in the database, never in a folder or file name, so it can change without moving a file | Decided |
| Policy search | Embeddings stored in the database, compared in Python | Fast enough for a small set of policies, with no extra service | Decided |
| Screens | React, TypeScript and Vite | The backend is Python, so no Node server is needed | Decided |
| Styling | Tailwind CSS 4 with our own colours. See [DESIGN.md](DESIGN.md) | One small set of values for every screen | Decided |
| Policies | A policy is a PDF, stored in the database next to its readers | One thing to manage. No public folder can leak it, and a copy of the database has everything | Decided |
| Reading PDFs | `pypdf` | Plain Python with nothing else to install | Decided |
| Showing PDFs | `react-pdf`, loaded only when needed | Works the same on phones, and a source in chat can later open the right page | Decided |
| Chat screen | Vercel AI SDK's `useChat`, on that screen only | Handles streaming and the Confirm card. A small hook of ours can replace it | Decided |
| Traces | Our own database rows | Outside tracing services would receive chat data | Decided |
| Sign-in | Email and password, with the session kept on the server. No registration: a system administrator creates accounts | A company gives out its own accounts, and the model never handles identity | Decided |

## Rules that keep the move to PostgreSQL easy

1. Use SQLAlchemy for every query. Don't write SQL that only SQLite understands.
2. Turn on foreign keys for every SQLite connection. They are off by default.
3. Create tables only through Alembic migrations. Use its batch mode, because SQLite can't make every table change directly.
4. Store times in UTC, money as whole cents, and IDs as UUIDs.
5. Keep transactions short. SQLite allows only one writer at a time. Never call a language model inside one.
6. Keep saved assistant state in its own file, separate from HR data.
7. Put policy search behind one interface, `PolicyIndex`, so pgvector can replace it.

**The move isn't a one-line change.** You will also copy the data, swap the search and saved-state parts, and run every test against PostgreSQL. With Supabase, also decide whether to keep your own login or use theirs.

## Leave rules

The specification doesn't define these. They are made-up rules for a demo company.

| Question | Default |
|---|---|
| Which types are there? | Annual (20 days a year), sick (10 days a year) and unpaid (no balance) |
| What is a leave year? | 1 January to 31 December |
| Can a request cross the year end? | No. Make one request for each year, because each uses its own balance |
| Are half days allowed? | No |
| Can leave start in the past? | Annual and unpaid: no. Sick: up to 7 days ago, because people report it afterwards |
| Which timezone decides "today"? | America/Toronto, for everyone |
| How is leave counted? | Whole working days. Weekends and listed holidays don't count. |
| Can a balance go below zero? | No. Pending requests reserve their days. |
| How much carries forward? | Up to 5 annual leave days, used by 31 March. Carried days are used first, and only for leave days up to that date |
| Can two requests overlap? | No |
| Who approves? | The employee's manager. Nobody can approve their own request. |
| What if the manager is away, or can't sign in? | A named backup approver decides. Without one, HR assigns another approver. See [RULES.md](RULES.md#who-becomes-the-approver) |
| What if someone has no manager? | HR assigns an approver |
| Can a request be withdrawn? | Yes while pending. Approved leave can be withdrawn before it starts, and the manager is told. |
| Can the dates be changed? | Yes, before the leave starts. The approver decides on the new dates, and approved leave stays in place until then. See [RULES.md](RULES.md#changing-the-dates) |
| How are people told? | A message inside the app. No email at first. |

## Request statuses

See [RULES.md](RULES.md#leave-request-statuses). It holds the only list of statuses and allowed changes.

## Privacy

- **Payroll summary shows:** pay period, gross pay, total deductions, net pay, pay date and the last four digits of the bank account.
- **Nobody can see another person's payroll**, including managers and HR.
- **Managers don't see** a direct report's phone number or address.
- **System administrators** manage accounts. They can't approve requests, and they see only their own payroll.
- **Saved chats** can contain salary amounts. Only the owner can open a chat, and they can delete it. Logs and traces never store the amounts.
- **A Confirm card expires** after 30 minutes.
- **All people and records are invented** (section 9 of the specification).

## The most important design rule

**The assistant has no approve tool.** [ADR 0002](adr/0002-managers-decide-outside-the-chat.md) explains why.
