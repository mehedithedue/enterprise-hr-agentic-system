# Issue tracker: TASKS.md and local Markdown

[docs/TASKS.md](../TASKS.md) is the one main list: 18 steps, each with numbered tasks. Work comes from there.

When a task is too big to build in one go, its spec and smaller tickets live as Markdown files in `.scratch/`.

## How the two fit together

- Name the folder after the task, such as `.scratch/6.10-make-ingest/`, and link the task at the top of the spec.
- Don't copy the whole of `TASKS.md` into tickets.
- New work that isn't in `TASKS.md` gets a task there first, in the step where it fits.
- Tick the task in `TASKS.md` only when all its tickets are finished and `make test` passes.

## Conventions

- One task per directory: `.scratch/<feature-slug>/`
- The spec is `.scratch/<feature-slug>/spec.md`
- Implementation issues are one file per ticket at `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01`, never a single combined tickets file
- Triage state is recorded as a `Status:` line near the top of each issue file (see `triage-labels.md` for the role strings)
- Comments and conversation history append to the bottom of the file under a `## Comments` heading

## When a skill says "publish to the issue tracker"

Create a new file under `.scratch/<feature-slug>/` (creating the directory if needed).

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. A number such as `6.10` means that task in `docs/TASKS.md`; also read its `.scratch/` folder if there is one.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a file with one **child** file per ticket.

- **Map**: `.scratch/<effort>/map.md` (the Notes / Decisions-so-far / Fog body).
- **Child ticket**: `.scratch/<effort>/issues/NN-<slug>.md`, numbered from `01`, with the question in the body. A `Type:` line records the ticket type (`research`/`prototype`/`grilling`/`task`); a `Status:` line records `claimed`/`resolved`.
- **Blocking**: a `Blocked by: NN, NN` line near the top. A ticket is unblocked when every file it lists is `resolved`.
- **Frontier**: scan `.scratch/<effort>/issues/` for files that are open, unblocked, and unclaimed; first by number wins.
- **Claim**: set `Status: claimed` and save before any work.
- **Resolve**: append the answer under an `## Answer` heading, set `Status: resolved`, then append a context pointer (gist + link) to the map's Decisions-so-far in `map.md`.
