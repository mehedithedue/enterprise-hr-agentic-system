# Plan

**Goal:** one HR assistant for policy questions, own records, leave requests, payroll summaries and support tickets, using made-up data only.

**Approach:** build everything in plain Python, then rebuild only the AI layer in LangChain and LangGraph. The same tests run on both.

**One change to the specification's order:** sign-in, permissions and audit move from phase 7 to the start, because every later step depends on them.

```
React + TypeScript: sign in | chat | inbox | admin
        |  session cookie; replies stream back
FastAPI: sign-in -> user_id, role
        |
AssistantEngine:  run()  resume()
   |                          |
plain Python (Part A)    LangGraph (Part B)
   '------------+-------------'
                |
HR service classes: permissions, leave rules, audit (no AI)
                |
SQLite: HR data | chats | traces
```

## Part A: plain Python

Steps 1 to 4 build a small HR app that works with no AI. From step 6 the assistant is added on top and calls the same service classes. Step 5 waits until after step 7, because only step 8 needs it.

**Build order:** 1, 2, 3, 4, 6, 7, 5, 8, then 9 onwards.

1. **Settle the rules.** *Check: BR-01 to BR-09 each have a planned test.*
2. **Set up the project.** *Check: one command starts everything, another runs all tests.*
3. **Sign-in, permissions and audit.** *Check: one employee can't read another's data.*
4. **The MVP: a basic HR app, no AI.** Contact details, balance, payroll, leave requests, approval, tickets and policies, each with a basic screen. *Check: Sara requests leave, Maya approves it and Sara sees the decision.* **Milestone: try every role before adding AI.**
5. **Leave extras, no AI (after step 7).** Withdraw, change dates, HR override, messages, team leave and the audit screen. *Check: a rejected date change leaves approved leave as it was.*
6. **Policy search, where AI starts.** Search by meaning, in the PDFs that HR uploads, each with chosen readers. *Check: known questions find the right section, a new file is found without a restart, and private policies stay private.*
7. **First assistant.** A narrow panel beside the chat shows live what it is doing: which tool, which search and which file. *Check: journeys A and C work, the steps appear while it works, and nobody can open another person's chat.*
8. **Leave and tickets through chat.** *Check: journey B works, and no prompt can approve a request.* **First useful demo.**
   - **8B. Judge the whole run.** Code and a second model score every step, not only the final answer: understanding, tools, arguments, order, errors, use of results and the answer. *Check: a failed case shows which step went wrong and why.*
9. **MCP.** Payroll moves behind its own small read-only server. *Check: an MCP client is allowed and refused exactly like the app.*
10. **Supervisor and specialists.** *Check: one request uses two specialists.*
11. **Attack it.** *Check: zero leaks and zero false approvals.*
12. **Measure and demo.** *Check: all 10 demo items pass, with known limits written down.*

## Service classes

- One class per area: `AccountService`, `ProfileService`, `LeaveService`, `PayrollService`, `TicketService` and `PolicyService`.
- Each is created with the database session and the signed-in person: `LeaveService(session, actor)`. Methods never ask who the user is, so the model can't choose someone else.
- Screens, assistant tools and the MCP server call the same methods. Rules live only there.
- Checking and saving are separate methods, so the form and the chat's Confirm card use the same check.
- Methods return data and clear reasons, never chat sentences. `services/` imports no AI library.

## Part B: LangChain and LangGraph

13. **Lab.** *Check: four small scripts show routing, user context, saved state, and pause and resume.*
14. **Agent and tools.** 15. **Flow and memory.** 16. **Pause and resume.** 17. **Specialists, guardrails and MCP.** *Check for each: the Part A tests still pass, with no change to the screens or HR services.*
18. **Compare the two.** *Check: accuracy, speed, cost and code size are published.*

[TASKS.md](TASKS.md) has the tasks for every step, and [ARCHITECTURE.md](ARCHITECTURE.md) shows what is built so far. Finish a step's check before starting the next.

## Later

**PostgreSQL:** change the database address, run the migrations, copy the data, swap the search and saved-state parts, then run the same tests.
