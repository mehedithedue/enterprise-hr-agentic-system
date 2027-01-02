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
| AI provider | A setting, written as `provider:model`. The `openai` library is the client for all of them, with another address and key | Gemini, Groq and xAI accept the same requests as OpenAI, so changing provider changes no code. Embeddings and chat get a setting each, because a provider can be good at one and not have the other | Decided |
| Changing provider | One line, `AI_PROVIDER`. A provider without an embedding model gets a small one that runs on this computer | Work goes on when one company's credit is used up. With the 40 questions and hybrid search, it had the right section in the top 5 for 25 of 30, and the OpenAI model for 26 | Decided |
| When the embedding model is down | A backup model with its own vectors, then words and metadata only, marked as limited | Search goes on by itself, and nobody reads "nothing found" as "no such policy" | Decided |
| When the chat model is down | One retry, then `CHAT_BACKUP`, then a polite reply | An answer a little later is better than an error. The backup is a setting, because it needs a second company's key | Decided |
| AI libraries | No Pydantic AI or LiteLLM in Part A. Pydantic itself checks the settings | Pydantic AI would write the agent loop that we want to write by hand first. See [ADR 0001](adr/0001-build-the-ai-layer-twice.md) | Decided |
| Adding policies | HR uploads a PDF and chooses who can read it | The permission is saved in the database, never in a folder or file name, so it can change without moving a file | Decided |
| Vector database | Chroma, run as a local server | A real vector database to learn with, installed with Python. pgvector can replace it after a move to PostgreSQL. See [ADR 0003](adr/0003-adapters-for-ai-services.md) | Decided |
| AI services | Behind our own interfaces, with one adapter each | A new provider or vector database changes one place | Decided |
| Embedding model | `openai:text-embedding-3-small`, a setting | Made for general use and cheap. Step 6.8 can show whether a larger one is needed. After a change, `make index` embeds everything again, and the cut-off must be chosen again | Decided |
| Splitting policies | By section. For embedding, a section over 1,200 characters is cut into chunks with 150 characters of overlap | Small chunks are found more exactly, and returning the whole section keeps a rule in one piece | Decided |
| Policy search | Hybrid: semantic, keyword (BM25) and metadata, merged with reciprocal rank fusion | Each finds what the others miss. Task 6.8 chooses how much each counts | Decided |
| When the embedding model or Chroma is down | Publishing is refused, and the policy stays a draft | Otherwise a published policy could be missing from search without anyone noticing | Decided |
| Scoring answers | Code checks the facts it can, and a second model judges the meaning. Code works out the total. The judge follows `AI_PROVIDER` | A model is needed to compare meanings, but shouldn't decide what passes | Decided. Task 8B.6 compares the judge with people |
| Screens | React, TypeScript and Vite | The backend is Python, so no Node server is needed | Decided |
| Styling | Tailwind CSS 4 with our own colours. See [DESIGN.md](DESIGN.md) | One small set of values for every screen | Decided |
| Policies | A policy is a PDF, stored in the database next to its readers | One thing to manage. No public folder can leak it, and a copy of the database has everything | Decided |
| Reading PDFs | `pypdf` | Plain Python with nothing else to install | Decided |
| Showing PDFs | `react-pdf`, loaded only when needed | Works the same on phones, and a source in chat can later open the right page | Decided |
| Chat screen | Vercel AI SDK's `useChat`, on that screen only | Handles streaming and the Confirm card. A small hook of ours can replace it | Decided |
| Asking by voice | [TinyASR](https://github.com/dkaraush/tinyasr) (Apache-2.0), run in the browser. Our own app serves its files, in one fixed version with checksums | A recording of someone's voice is private, and this way it never leaves their device. It costs nothing per question. The browser's built-in speech recognition can send the recording to the browser's maker. The price is a download of about 41 MB the first time | Decided |
| Choosing a service | A model fills in a small form, and plain code goes where the form says | The choice can be tested alone (7.9), and the model can only name a service that exists | Decided for now. Task 7.20 compares it with a loop that can use several tools |
| Remembering a chat | Only the form reads the last 12 messages. It writes the new one as a full question, and everything after it sees only that question | An old answer can be wrong or out of date. What the writing model never sees, it can't repeat as a fact. It costs no extra model call | Decided |
| Which sections an answer depends on | All that the model got, not only the ones it names | A sentence can come from a section that the model forgot to name. Hiding an old answer too often is safer than showing a private one | Decided |
| Saved chats | In the HR database, next to the other records | The owner, the list and deleting work the same with both engines, and every check uses the one permission function | Decided |
| Where the assistant is | Its own page, `/assistant`, with the normal menu beside it | Refresh, Back and links work, and there is room for the steps and sources. A floating bubble has neither | Decided |
| What the Steps panel gets | Safe facts from a fixed list for each tool, never raw arguments, results or errors | A raw payload could show a salary, a private policy or an internal error. A fixed list can only show what we chose | Decided |
| Traces | Our own database rows | Outside tracing services would receive chat data | Decided |
| Sign-in | Email and password, with the session kept on the server. No registration: a system administrator creates accounts | A company gives out its own accounts, and the model never handles identity | Decided |

## Rules that keep the move to PostgreSQL easy

1. Use SQLAlchemy for every query. Don't write SQL that only SQLite understands.
2. Turn on foreign keys for every SQLite connection. They are off by default.
3. Create tables only through Alembic migrations. Use its batch mode, because SQLite can't make every table change directly.
4. Store times in UTC, money as whole cents, and IDs as UUIDs.
5. Keep transactions short. SQLite allows only one writer at a time. Never call a language model inside one.
6. Keep LangGraph's own saved state (its checkpoints) in its own file, separate from HR data. The chats people see are normal tables.
7. Keep the vector database behind one interface, `VectorStore`, so pgvector can replace Chroma.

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
- **The model gets one record of the person's own,** and only when they ask about it: the profile, one year's balance or one pay period, with the amounts. They go to the AI provider. That is fine for made-up data. A real company would first need an agreement with the provider, or a model of its own.
- **A Confirm card expires** after 30 minutes.
- **All people and records are invented** (section 9 of the specification).

## The most important design rule

**The assistant has no approve tool.** [ADR 0002](adr/0002-managers-decide-outside-the-chat.md) explains why.
