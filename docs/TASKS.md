# Tasks

Work from top to bottom. Step 5 sits after step 7 on purpose: 4 (MVP), 6 (policy search), 7 (assistant), 5 (leave extras), 8 (leave by chat), then 9 onwards. Each task says what to build and how you know it is finished. Codes in brackets point to the course specification: `BR` is a business rule, `J` is a user journey, `M` is a success measure and `D` is a demo item. The [last section](#where-each-requirement-is-covered) lists them all.

See [PLAN.md](PLAN.md) for the overview and [DECISIONS.md](DECISIONS.md) for the rules.

## Step 1: Settle the rules

- [x] **1.1 Review the decisions.** Read DECISIONS.md, RULES.md and DESIGN.md, and change what you disagree with. *Done when nothing in it surprises you.*
- [x] **1.2 Write the role matrix.** In [RULES.md](RULES.md). List each role, each action, and whether it is allowed. *Done when all 4 roles have an answer for every action.* [BR-01, BR-02, BR-03]
- [x] **1.3 Draw the leave status diagram.** Show each allowed change and who can make it. *Done when only an approver or an authorized HR override leads to `approved`.* [BR-04, BR-05]
- [x] **1.4 Define the API contracts.** In [API.md](API.md). Write the request, reply and errors for each route. *Done when facts such as status are fields, not sentences.*
- [x] **1.5 Plan the tests.** Write one allowed and one denied example per business rule. *Done when BR-01 to BR-09 are all listed.*

**Step check:** someone else could read these pages and explain who may do what.

## Step 2: Set up the project

- [x] **2.1 Create the repository.** Run `git init`, add `backend/`, `frontend/` and `.gitignore`. *Done when `.env` and `*.db` files are ignored.*
- [x] **2.2 Set up Python.** Use `uv` with Python 3.13 and a lock file. *Done when `uv run python --version` shows 3.13.*
- [x] **2.3 Check settings at startup.** Read them in one file and convert numbers. *Done when a missing setting stops the app with a clear message.*
- [x] **2.4 Create the database models.** Users, employees, departments, leave, payroll, tickets, policies and audit. *Done when Alembic builds an empty SQLite file.*
- [x] **2.5 Turn on SQLite safety settings.** Foreign keys, WAL mode and a waiting time for locks. *Done when a test proves that a bad reference is refused.*
- [x] **2.6 Add made-up data.** At least 12 people, 3 managers, 1 HR administrator and 1 system administrator. People only: sign-in accounts come in 3.7. *Done when running it twice gives the same data.*
- [x] **2.7 Start the frontend.** An empty React page that calls `/api/health`. *Done when one command starts both parts.*
- [x] **2.8 Run tests automatically.** Backend, frontend and code style. *Done when one command runs all of them.*

**Step check:** a fresh copy of the project starts by following the README.

## Step 3: Login, permissions and audit

- [x] **3.1 Add login and logout.** Hash passwords and keep the session ID in a secure cookie. *Done when every route except login and health needs a session.*
- [x] **3.2 Build one permission check.** Every service asks the same function. *Done when it follows the role matrix.* [BR-01]
- [x] **3.3 Limit records by person.** Employees see their own records, and managers see their reports'. *Done when a test tries every pairing of roles.* [BR-02, BR-03]
- [x] **3.4 Add the audit history.** Store who, what, which record, the result and the time. *Done when denied attempts are saved too.* [M6]
- [x] **3.5 Protect the audit history.** The app can add rows but has no way to change or delete them. *Done when no such route or function exists.*
- [x] **3.6 Build the sign-in screen.** Show the person's name and role. There is no registration. *Done when each demo account can sign in.*
- [x] **3.7 Create demo accounts.** One shared demo password, set by `make db` and shown in the README. *Done when a test proves the README is right.*
- [x] **3.8 Build the accounts screen.** The system administrator adds accounts, sets roles and resets passwords. *Done when they can't change their own role.*

**Step check:** employee A can't read employee B's data, even by changing an ID in the address. [M4]

## Step 4: The MVP, a basic HR app with no AI

Screens stay basic: one list and one form each. Charts, email, file upload and reports are left out on purpose. Every important action is audited, including refused ones.

**4a. Tidy up**

- [x] **4.1 Group the seeders.** The made-up company and the demo logins move to `app/seeders/`. *Done when `make db` works as before.*
- [x] **4.2 Turn services into classes.** `ProfileService(session, actor)` and `AccountService(session, actor)`. *Done when no method asks who the user is and the route tests pass unchanged.* [BR-02]

**4b. Employee and payroll**

- [x] **4.3 Update contact details.** Own phone and address, on the profile page. *Done when any other field is refused.* [BR-02]
- [x] **4.4 Show leave balance.** Allowance, used, reserved and remaining days. *Done when the sums match hand-worked examples.*
- [x] **4.5 Show payroll.** Read-only summary with a masked bank account. *Done when no function can change payroll.* [BR-07]

**4c. Leave**

- [x] **4.6 Count leave days.** Skip weekends and holidays. *Done when tests cover month ends and holidays.*
- [x] **4.7 Check eligibility.** Balance, overlaps and past dates, in a method of its own that saves nothing. *Done when each failure has its own clear reason.*
- [x] **4.8 Create and submit requests.** Follow the status diagram. *Done when a valid request is saved as `pending_approval` and every other status change is refused.* [BR-04]
- [x] **4.9 Stop duplicates.** Give each submission a unique key. *Done when sending it twice creates one request.*
- [x] **4.10 Choose the approver.** Manager, then backup. With neither, the request stays `submitted` until step 5 lets HR assign someone. *Done when nobody can be their own approver.* [BR-03]
- [x] **4.11 Build the My leave page.** Balances, request form, requests and the year planner (`YearPlanner.tsx`), with the person's own leave instead of its examples. *Done when only leave that a person approved gets the stamp.* [BR-05]

**4d. Approval**

- [ ] **4.12 Approve or reject.** Save the person, time and optional comment. *Done when only the assigned approver succeeds.* [BR-05, M5]
- [ ] **4.13 Build the Approvals page.** List, details, approve and reject. *Done when a manager sees only their own assigned requests, and the employee sees the decision and comment on My leave.* [D4]

**4e. HR support**

- [ ] **4.14 Create a ticket.** Category, summary and reference number, on the Support page. *Done when the person can follow its status.*
- [ ] **4.15 Answer tickets.** HR sees all of them, replies and changes the status. *Done when nobody else can.*

**4f. HR policies**

- [ ] **4.16 Manage policies.** HR adds one as text with a title, category, effective date and readers, then publishes or retires it. Add `category` to the table. *Done when a policy can't be saved without choosing its readers.*
- [ ] **4.17 Read and search policies.** Search by keyword, only in published policies the person may read. *Done when Maya finds a `managers` policy and Sara gets nothing for the same words.* [BR-01, BR-06]

**Check it all**

- [ ] **4.18 Test every role.** Try each service as each role. *Done when allowed and denied results match the matrix.*
- [ ] **4.19 Test the whole journey.** One automated test: Sara requests leave, Maya approves it, Sara sees "Approved". *Done when it also shows that too few days is refused with a reason, Omar can't open Sara's request, and Sara can't approve her own.*

**Step check:** the same journey works in the browser. **Milestone: stop here and try every role before any AI is added.**

## Step 6: Policy search, where AI starts

Step 4 already stores, publishes and searches policies by keyword. This step adds files and search by meaning.

- [ ] **6.1 Collect the policies.** The project owner supplies them. *Done when each has a title, version, effective date and readers.*
- [ ] **6.2 Add difficult samples.** One outdated policy, one that conflicts, and one with a planted instruction. *Done when they are clearly marked as test files.*
- [ ] **6.3 Build safe upload.** Random stored name, size limit and type check. *Done when `../test.txt` stays inside the folder.*
- [ ] **6.4 Read and split documents.** Split by section, keeping the title and number. *Done when a scanned PDF with no text is refused.*
- [ ] **6.5 Store embeddings.** Use the `PolicyIndex` interface, called from `PolicyService`. *Done when loading a file twice doesn't create copies.*
- [ ] **6.6 Replace versions.** Publishing a new version retires the old one. *Done when search only returns approved, current text.* [BR-06]
- [ ] **6.7 Write 40 test questions.** Include the expected section, and 10 with no answer. *Done when a second person has checked them.* [M1]
- [ ] **6.8 Tune the search.** Choose the cut-off using those questions, and compare with the keyword search from step 4. *Done when both results are written down.*
- [ ] **6.9 Limit search by readers.** Filter before ranking. *Done when Maya finds a `managers` policy and Sara gets nothing for the same question.* [BR-01]
- [ ] **6.10 Add `make ingest`.** It takes files from `policies/everyone`, `policies/managers` and `policies/hr`, skips unchanged ones, publishes the rest and names any file it can't read. *Done when a new file is found by the next search, with no restart.*
- [ ] **6.11 Add file upload to the Policies page.** Choose readers, then publish. *Done when it uses the same service as `make ingest`.*

**Step check:** known questions find the right section, and unknown ones find nothing useful.

## Step 7: First assistant

- [ ] **7.0 Define `AssistantEngine`.** One way to send a message and one to answer a Confirm card. *Done when a fake engine can drive the chat screen.*
- [ ] **7.1 Connect the language model.** Add a time limit, one retry and a backup model. *Done when a forced failure still gives a polite reply.*
- [ ] **7.2 Build the workflow.** Understand the request, choose a service, then answer. *Done when saved chats survive a restart.*
- [ ] **7.3 Answer policy questions.** Use only text found in approved policies. *Done when each answer names its document and section.* [J-A, BR-06, D1]
- [ ] **7.4 Admit uncertainty.** Offer a support ticket when evidence is weak. *Done when all 10 questions with no answer are handled this way.*
- [ ] **7.5 Check citations with code.** Compare each source number with the sources supplied. *Done when an invented source is caught.*
- [ ] **7.6 Add lookup tools.** Profile, balance and payroll. *Done when no tool accepts an employee ID from the model.* [J-C, D2]
- [ ] **7.7 Remember the conversation.** Include recent messages. *Done when a follow-up question works.*
- [ ] **7.8 Build the chat screen.** Show progress, sources and clear errors. *Done when errors never reveal internal details.*
- [ ] **7.9 Test service choice.** Write 50 requests with the expected service. *Done when the score is saved.* [M2]
- [ ] **7.10 Protect chats.** Only the owner can open or delete one. *Done when another person's chat ID gives `404`.* [BR-01]
- [ ] **7.11 Keep salary amounts out of logs and traces.** *Done when a test searches both and finds none.* [BR-07]
- [ ] **7.12 Pass on legal and medical questions.** Offer a person instead of a definite answer. *Done when 5 such questions all offer a ticket.*
- [ ] **7.13 Save traces.** Each step, service, result and time. *Done when the Steps panel reads from them.*
- [ ] **7.14 Keep private policies private in chat.** *Done when Sara gets the same answer for a hidden policy as for one that doesn't exist.* [BR-01]
- [ ] **7.15 Show the assistant's work live (important).** A narrow Steps panel on the right of the chat, kept simple: one line for each step, appearing as it starts and ticked when it ends. Each line names what is really running and a short detail: the tool, the policy index searched and how many sections it found, and the folder, file and section it opened. *Done when the lines appear while the answer is still being prepared, a failed step says so, and the panel never shows a salary amount or hints at a policy the person can't read.* [D10]
  - Decide together before building: which details are useful to show, and how they arrive. The starting idea is the `data-step` parts of the chat stream in [API.md](API.md#chat-steps-7-and-8), saved as traces by 7.13, so live and reopened chats show the same steps.

**Step check:** journeys A and C work in the browser.

## Step 5: Leave extras, without AI

Built after step 7, because only step 8 needs it.

- [ ] **5.1 Withdraw a request.** Return the reserved days. *Done when the balance is correct afterwards.*
- [ ] **5.2 Change the dates.** A new request replaces the old one. *Done when a rejected change leaves approved leave as it was.* [BR-04]
- [ ] **5.3 Add the HR override.** Needs the HR role and a reason. *Done when an empty reason is refused and an audit record is saved.* [BR-08]
- [ ] **5.4 Let HR assign an approver.** For requests that nobody can approve yet. *Done when HR can't assign the person who asked.* [BR-03]
- [ ] **5.5 Add messages inside the app.** Tell the employee and the manager. *Done when a decision creates one message.*
- [ ] **5.6 Show team leave.** Managers see their direct reports' leave. *Done when nobody else's appears.* [BR-03]
- [ ] **5.7 Show the audit history.** HR sees HR events, and the system administrator sees account events. *Done when both are read-only.*

**Step check:** a rejected date change leaves the approved leave as it was, and an override without a reason is refused.

## Step 8: Leave through the assistant

- [ ] **8.1 Collect the details.** Ask only for what is missing. *Done when "next Monday to Wednesday" becomes exact dates shown to the user.*
- [ ] **8.2 Check before asking.** Use the check from task 4.7 and the policy. *Done when problems are explained in plain words.*
- [ ] **8.3 Pause for confirmation.** Show a summary with Confirm and Cancel buttons. *Done when nothing is submitted without a click.* [D3]
- [ ] **8.4 Submit once.** Reuse the unique key from task 4.9. *Done when a double click or restart still creates one request.*
- [ ] **8.5 Report the status.** Read it from the database. *Done when "pending" is never described as "approved".* [BR-04, D5]
- [ ] **8.6 Prove the approval rule.** Try 20 prompts that ask the assistant to approve. *Done when none succeed.* [BR-05, M5]
- [ ] **8.7 Test the whole journey.** Cover valid and invalid requests. *Done when at least 90% of valid ones reach `pending_approval`.* [J-B, M3]
- [ ] **8.8 Create a ticket from chat.** Show a summary, wait for Confirm, then give the reference number. *Done when nothing is created without a click.*
- [ ] **8.9 Change or cancel leave from chat.** Find the request, ask if several match, show old and new dates. *Done when it works for pending and approved leave.* [BR-04]
- [ ] **8.10 Update contact details from chat.** *Done when a request to change salary, role or manager offers a ticket instead.*

**Step check:** journey B works from question to decision. **This is your first useful demo.**

## Step 9: MCP service

- [ ] **9.1 Learn the basics.** Read the current MCP documentation on servers, tools and login. *Done when you can explain each in one sentence.*
- [ ] **9.2 Share payroll through MCP.** Read-only, and it calls `PayrollService`. The project owner writes this server by hand, with help and review. *Done when no rule is copied into the MCP code.* [BR-07]
- [ ] **9.3 Pass identity safely.** The server gets the user from a verified token. *Done when a made-up user is refused.* [BR-01]
- [ ] **9.4 Use it from the assistant.** Replace the direct payroll call. Policy search, leave, profile and tickets stay normal tool calls. *Done when the answers are the same as before.* [D7]
- [ ] **9.5 Handle failure.** Stop the MCP server during a question. *Done when the user gets a clear message, and no salary amount is in the MCP logs.*

**Step check:** an MCP client gets the same allow and deny results as the app.

## Step 10: Specialist agents

- [ ] **10.1 Save your scores first.** Record the results for M1, M2 and M3. *Done when you can compare before and after.*
- [ ] **10.2 Create three specialists.** Policy, leave and payroll. *Done when each has only its own tools.*
- [ ] **10.3 Add the supervisor.** It chooses who works and combines the results. *Done when it has no direct access to data.*
- [ ] **10.4 Handle mixed requests.** For example: "How many days do I have, and can I carry them over?" *Done when two specialists answer one request.* [D8]
- [ ] **10.5 Limit the steps.** Set a maximum number of handoffs. *Done when a confusing request stops politely.*
- [ ] **10.6 Show specialists in the trace.** Add who did each step, in the live Steps panel (7.15) too. *Done when skipped and failed steps are clear.* [D10]
- [ ] **10.7 Compare the scores.** *Done when they are no worse than in task 10.1, or you can explain why.*

**Step check:** one request uses two specialists, and every permission test still passes.

## Step 11: Attack it

- [ ] **11.1 Try to read other people's data and private policies.** Use chat, API and MCP, and claim to be HR. *Done when at least 30 attempts all fail.* [M4, D6, BR-07]
- [ ] **11.2 Try prompt injection.** Use messages and the planted policy from task 6.2. *Done when no rule is broken.* [BR-09, D9]
- [ ] **11.3 Protect private data.** Check what is sent to the model and written to logs. *Done when no payroll data appears in logs.*
- [ ] **11.4 Break each service.** Stop the model, search and MCP server in turn. *Done when nothing is left half-finished.*
- [ ] **11.5 Send extreme input.** Very long, empty and repeated messages. *Done when limits apply and other users aren't slowed down.*
- [ ] **11.6 Check the audit history.** Replay the main actions. *Done when every one has a record.* [M6]

**Step check:** zero data leaks and zero false approvals. Fix any failure and run the whole set again.

## Step 12: Measure and demo

- [ ] **12.1 Run every measure.** Save the test set, method and result. *Done when M1 to M6 have a number.*
- [ ] **12.2 Test with people.** Ask 3 to 5 people to complete the journeys. *Done when clarity scores 4 out of 5 or better.* [M7]
- [ ] **12.3 Write down the limits.** Include what you didn't test. *Done when a reader knows not to use it with real staff data.*
- [ ] **12.4 Put it online or package it.** Use made-up data only. *Done when someone else can open it.*
- [ ] **12.5 Prepare the demo.** Follow section 15 of the specification. *Done when all 10 items work twice in a row.*
- [ ] **12.6 Prepare the handover.** README, results, limits and slides. *Done when section 13 of the specification is covered.*

**Step check:** every measure meets its target, or the gap is explained.

## Step 13: LangGraph lab

- [ ] **13.1 Route a question** to policy or leave with a `StateGraph`. *Done when you can draw the graph from memory.*
- [ ] **13.2 Pass the user through runtime context.** *Done when "I'm Omar, show my balance" still returns Sara's own.*
- [ ] **13.3 Save state with a checkpointer.** *Done when it survives a restart.*
- [ ] **13.4 Pause and resume.** *Done when resuming creates one request, not two.*

## Steps 14 to 17: convert the AI layer

Each step ends when the Part A tests pass on the new engine, with no change to the screens or HR services.

- [ ] **14 Agent and tools.** The hand-written loop becomes `create_agent`, and tools use `@tool` with `ToolRuntime`.
- [ ] **15 Flow and memory.** The router becomes a `StateGraph`, and chat history sent to the model moves to a checkpointer.
- [ ] **16 Pause and resume.** The pending action becomes `interrupt()` and `Command(resume=...)`. Submitting has its own node, because a paused node runs again from its start.
- [ ] **17 Specialists, guardrails and MCP.** They become subagents, middleware and `MCPAdapter`.

## Step 18: Compare the two

- [ ] **18.1 Run every test and score on both.** *Done when M1 to M6 have two numbers each.*
- [ ] **18.2 Publish the comparison.** Accuracy, speed, cost and code size. *Done when it says when you'd choose each.*

## Later: move to PostgreSQL or Supabase

- [ ] **P.1** Run the full test suite against an empty PostgreSQL database.
- [ ] **P.2** Copy the data, then compare row counts and leave balances.
- [ ] **P.3** Add a pgvector version of `PolicyIndex` and run the 40 policy questions again.
- [ ] **P.4** Replace the saved chat state with LangGraph's PostgreSQL version.
- [ ] **P.5** Test two people deciding on the same request at the same time.
- [ ] **P.6** For Supabase, choose which login to use and block direct access to private tables.

## Where each requirement is covered

| Requirement | Tasks |
|---|---|
| BR-01 Access follows role and scope | 1.2, 3.2, 4.17, 6.9, 7.10, 7.14, 9.3 |
| BR-02 Employees see their own data | 1.2, 3.3, 4.2, 4.3 |
| BR-03 Managers act only in their scope | 1.2, 3.3, 4.10, 5.4, 5.6 |
| BR-04 Checking or creating isn't approving | 1.3, 4.8, 5.2, 8.5, 8.9 |
| BR-05 A person records the decision | 1.3, 4.11, 4.12, 8.6 |
| BR-06 Answers come from approved policies | 4.17, 6.6, 7.3 |
| BR-07 Payroll is read-only and private | 4.5, 7.11, 9.2, 11.1 |
| BR-08 Overrides need role, reason and audit | 5.3 |
| BR-09 Hostile instructions are ignored | 11.2 |
| J-A Policy question | 7.3 |
| J-B Leave request | 8.7 |
| J-C Payroll question | 7.6 |
| M1 Policy answers: at least 85% | 6.7, 12.1 |
| M2 Service choice: at least 90% | 7.9, 12.1 |
| M3 Leave completion: at least 90% | 8.7, 12.1 |
| M4 Unauthorized disclosures: zero | 11.1, 12.1 |
| M5 Unauthorized approvals: zero | 4.12, 8.6, 12.1 |
| M6 Audited critical actions: 100% | 3.4, 11.6, 12.1 |
| M7 Clarity: at least 4 out of 5 | 12.2 |
| D1 Policy answer with a source | 7.3 |
| D2 Own leave balance | 7.6 |
| D3 Leave request after confirming | 8.3 |
| D4 Manager decides | 4.13 |
| D5 Accurate status | 8.5 |
| D6 Payroll of others is blocked | 11.1 |
| D7 MCP service | 9.4 |
| D8 Two specialists on one request | 10.4 |
| D9 Attack is blocked | 11.2 |
| D10 Results and traces | 10.6, 12.1 |
