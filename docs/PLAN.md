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
HR services: permissions, leave rules, audit (no AI)
                |
SQLite: HR data | chats | traces
```

## Part A: plain Python

1. **Settle the rules.** *Check: BR-01 to BR-09 each have a planned test.*
2. **Set up the project.** *Check: one command starts everything, another runs all tests.*
3. **Sign-in, permissions and audit.** *Check: one employee can't read another's data.*
4. **HR services, no AI.** *Check: allowed and denied cases pass for every role.*
5. **Leave workflow, no AI.** *Check: submitting twice creates one request.*
6. **Policy search.** Add policies with `make ingest` or the HR screen, each with chosen readers. *Check: known questions find the right section, a new file is found without a restart, and private policies stay private.*
7. **First assistant.** *Check: journeys A and C work, and nobody can open another person's chat.*
8. **Leave and tickets through chat.** *Check: journey B works, and no prompt can approve a request.* **First useful demo.**
9. **MCP.** *Check: an MCP client is allowed and refused exactly like the app.*
10. **Supervisor and specialists.** *Check: one request uses two specialists.*
11. **Attack it.** *Check: zero leaks and zero false approvals.*
12. **Measure and demo.** *Check: all 10 demo items pass, with known limits written down.*

## Part B: LangChain and LangGraph

13. **Lab.** *Check: four small scripts show routing, user context, saved state, and pause and resume.*
14. **Agent and tools.** 15. **Flow and memory.** 16. **Pause and resume.** 17. **Specialists, guardrails and MCP.** *Check for each: the Part A tests still pass, with no change to the screens or HR services.*
18. **Compare the two.** *Check: accuracy, speed, cost and code size are published.*

[TASKS.md](TASKS.md) has the tasks for every step. Finish a step's check before starting the next.

## Later

**PostgreSQL:** change the database address, run the migrations, copy the data, swap the search and saved-state parts, then run the same tests.
