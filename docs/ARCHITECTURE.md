# How the app works today

Read this to understand the app without opening the code. It describes **only what is built now**. [PLAN.md](PLAN.md) shows where we are going.

It is compared with the code and updated with every part we build.

| Works now | Not built yet |
|---|---|
| Sign in, sign out, change password | The 40 test questions, the limits they choose, and re-ranking (rest of step 6) |
| Accounts screen for the system administrator | The assistant's screen, its tools and its sources (rest of step 7) |
| Own profile, and changing own phone and address | Changing anything by chat (8) |
| Own leave balance, latest payroll and year planner | |
| Asking for leave, following it, changing its dates and withdrawing it | |
| Approving or rejecting leave, and seeing the team's leave | |
| HR: naming an approver, and overriding a decision | |
| Notifications inside the app | |
| The audit history, for HR and the system administrator | |
| Support tickets, and HR's replies | |
| Policies: HR adds and publishes them, everyone reads them and searches by meaning, words and metadata | |
| Permissions and audit history behind all of it | |

The only AI people can use so far is in policy search: a model turns text into numbers, so that we can compare meanings. The assistant has routes and saved chats, but no screen yet. It answers policy questions with their sources. For a person's own records it only points to the right page.

## The big picture

```
 Browser: React screens                       http://localhost:5173
    |   sends the session cookie with every request
    v
 Vite: serves the screens, passes /api on
    |
    v
 FastAPI                                      http://localhost:8000
    |
    |   1. Guard       Did a change come from our own site?
    |   2. Who is it?  Cookie -> session -> account -> Actor
    |   3. Route       Is the input the right shape?
    |   4. Service     May they? What are the HR rules? Save it
    v
 SQLite: one file, backend/hr.db

 Only policy search goes further, through backend/app/ai/:
   Chroma, the vector database                 http://localhost:8001
   an AI provider, over the internet
```

Each layer has one job, and only talks to the next one:

| Layer | Its job | It never |
|---|---|---|
| **Screen** `frontend/src/features/` | Shows what the API returns | Works out a balance or a permission |
| **Route** `backend/app/routes/` | Checks the shape of the input, calls one service, shapes the answer | Holds an HR rule |
| **Service** `backend/app/services/` | Checks permission, applies the rules, saves, writes the audit record | Asks who the user is |
| **RAG** `backend/app/ai/rag/` | Cuts policies into chunks, embeds them, and searches what the service hands it | Decides who may read what |
| **AI adapter** `backend/app/ai/adapters/` | Talks to one outside AI product, in the shape of our own interface | Knows about people, policies or permissions |
| **Model** `backend/app/models/` | Describes a table and the limits the database enforces | Knows about people or permissions |

**Services are the fixed HR rules. Everything for AI is in `backend/app/ai/`:**

```
ai/
  ports.py        our own interfaces: Embedder, LanguageModel, VectorStore
  setup.py        chooses the adapters
  adapters/       one file for each outside product
    model_client.py      the only place that calls a model
    chroma_store.py
  agent/          the assistant
    engine.py            what every engine must do, and the parts an answer is made of
    stream.py            those parts -> the stream the browser reads
    python_engine.py     the plain Python engine: understand, choose, answer
    policy_answers.py    search, then an answer from the sections found
    record_answers.py    own profile, balance or payroll, then an answer from it
    answering.py         main model, backup, polite end
    steps.py             starts, times and ends one step
  rag/            finding the right policy text
    chunking/            PDF -> sections -> chunks with metadata
    embedding/           chunks -> numbers in the vector database, and `make index`
    retrieval/           semantic, keyword and metadata search, merged
  evals/          40 questions, a judge, `make eval`, which scores the search, and
                  `make eval-answers`, which scores the assistant
```

**Why so strict?** Later the assistant and the MCP server will call the same services. If a rule lived in a screen or a route, they would walk around it.

## The idea that holds it together: the Actor

An `Actor` is the signed-in person: their employee ID, name, email and role. It is built from the session and nothing else.

Every service is created with one:

```
LeaveService(session, actor).get_own_balance()
                      ^
                      fixed before the method is called
```

No method takes "the current user" as input. So a request, and later the model, has no place to write someone else's name. The word "session" means two things here: the first argument is the *database* session, while the Actor comes from the *sign-in* session.

The Actor says **who is asking**. The permission check says **what they may see**. Both are needed.

## A request that works

Sara opens **My leave**:

```
 Screen      GET /api/me/leave-balance          (no employee ID anywhere)
 Who is it?  hash the cookie, find the session -> Actor(Sara, employee)
 Route       is `year` missing, or between 2000 and 2100? yes
 Service     authorize(Sara, leave_balance.read, Sara's record) -> allowed
             read her allowances and requests, work out the balance
 Route       turn it into JSON
 Screen      draw the day strip
```

## A request that is refused

Sara guesses an address with Omar's ID:

```
 GET /api/employees/<Omar's ID>/leave-balance
 Service     authorize(Sara, leave_balance.read, Omar's record)
             her role covers "Own" only, and this isn't hers
             -> save an audit record: Sara, leave_balance.read, denied
             -> 404 "We couldn't find that."
```

There are two kinds of refusal:

| Answer | Meaning | Example |
|---|---|---|
| `403` | Your role can never do this, or not to your own record | Sara opens the accounts list |
| `404` | Your role can do it, but not to this record | Sara opens Omar's balance |

An ID that doesn't exist also gives `404`, and is audited in the same way. **If it didn't,** Sara could learn which IDs are real by comparing answers.

The whole decision is one function, `authorize()` in `backend/app/services/permissions.py`. It reads a table copied from [RULES.md](RULES.md#role-matrix), and a test fails if the two differ.

## A request that changes something

Sara edits her phone number:

```
 PATCH /api/me/contact  {"phone": "416-555-0199"}
 Guard       from our own site?                   no -> 403
 Who is it?  signed in?                           no -> 401
 Route       only `phone` and `address` sent?     no -> 422
 Service     may she?                             no -> audit it, 403 or 404
             is it a real phone number?           no -> 422, shown beside the field
             change the number + add the audit record
             commit both together
 Screen      show the profile the server sent back
```

- **Both or neither.** The change and its audit record are saved in one commit, so a change can't be missing from the history.
- **Extra fields are refused, not ignored.** Sending `salary` or `employee_id` fails the whole request.
- **The history says "phone", not the number.** It is never deleted, so private values stay out of it.

## Signing in

```
 email + password
   -> too many tries? 5 in 15 minutes for one email and network address -> 429
   -> check the password against its Argon2 hash
   -> make a random secret
        the browser gets the secret, in a cookie JavaScript can't read
        the database gets only a hash of the secret
```

- **Someone who copies the database can't sign in with it,** because it holds only hashes.
- **The account is read again on every request.** A new role, or an account that was turned off, counts at once.
- **A wrong email and a wrong password look the same,** and take the same slow work, so nobody can test who has an account.
- **A session lasts 12 hours.** Changing your password ends your other sessions.
- **A temporary password must be changed first.** Until then, other routes answer `403`.
- **There is no registration.** The system administrator creates accounts on the Accounts screen.

Sign-in is a set of functions, not a service class, because there is no Actor until it finishes.

## How a leave balance is worked out

The database stores what each person starts the year with, and their requests. It doesn't store the result:

```
 remaining = allowance + carried - used - reserved

 used      days in approved requests
 reserved  days in requests still waiting for a decision
```

So rejecting a request frees its days with no extra code. **If we stored the result,** every approval, rejection and withdrawal would have to update it, and one mistake would leave it wrong.

**Carried days end on 31 March.** After that, only the ones taken in time still count. Example: 20 days, 3 carried, and approved leave from Tuesday 30 March to Friday 2 April 2027 (4 days). Two of those days fall in March, so 2 carried days count:

| | Allowance | Carried | Used | Remaining |
|---|---|---|---|---|
| On 31 March | 20 | 3 | 4 | 19 |
| On 1 April | 20 | 2 | 4 | **18** |

"Today" is always the date in Toronto, from `backend/app/clock.py`. Weekends and holidays are skipped by `backend/app/services/leave_days.py`.

## Asking for leave

```
 The form                            The service
 --------                            -----------
 dates chosen   -> check             every problem at once, nothing saved
 Send request   -> 1. create         check the rules, save a draft
                   2. submit + key   check again, name the approver, save
 "Sent to Maya Chen"                 status: pending_approval
```

A draft holds no days and is only a preparation. Later the assistant can prepare one too, and the person still has to send it.

**The rules, all in `LeaveRules.check()`:**

| Rule | Example |
|---|---|
| Weekends and holidays don't count | 25 to 30 March 2027 is 3 days: Good Friday and a weekend fall inside |
| Not in the past. Sick leave can start up to 7 days ago | |
| Not over the end of a year | Make one request for each year |
| Not over leave you already asked for | Rejected leave doesn't block its dates |
| Enough days left | Days still waiting for a decision count as gone |
| Carried days only pay for leave up to 31 March | Sara has 20 + 3 days, but can take only 20 in June |

**Why check again when sending?** Days may have passed, or other leave may have been booked, since the draft was made.

**What if the same request arrives twice?** The browser makes a random key for each request it sends and repeats that key when it tries again. The service finds the request already saved with that key and returns it, so a double click or a lost answer never books the days twice.

**What if two different requests arrive at the same moment?** Both could see "3 days left" and both spend them. So `submit()` starts by writing to the person's own row. The database allows one writer at a time, so the second request waits, then sees what the first one booked.

**Who decides?** The manager, or the manager's backup when the manager is on leave today or has no working account that may decide. If neither can, the request stays `submitted` and the screen says that HR will choose. See [RULES.md](RULES.md#who-becomes-the-approver).

**The stamp** on My leave is drawn only from a saved decision: who decided, and when. A request that was only sent never shows the word "Approved".

## Deciding on leave

```
 Maya opens Approvals   GET the requests waiting for her, and nobody else's
 Approve or Reject      POST the decision, with an optional comment
 Service                may she decide this one?         no -> audit it, 403 or 404
                        is it still waiting?             no -> 409
                        if approving, enough days?       no -> 422
                        save the status, who, when and the comment
 Sara opens My leave    sees the stamp with Maya's name
```

**Two things must both be true:** the role may decide, and the request names this person as its approver. So another manager gets `404`, and nobody can decide their own request. If the service missed that last one, the database would still refuse it.

**A decision is final for the approver.** Only HR can change it, with an override. If two answers arrive at the same moment, the second waits, then finds the request already decided and gets `409`.

**Only a person's screen can decide.** The code is split in two for this reason:

| Class | Holds | Who will use it |
|---|---|---|
| `LeaveService` | Balance, check, ask, change dates, withdraw, read | Screens and the assistant |
| `LeaveDecisionService` | Approve, reject, override, name an approver | Screens only |
| `LeaveRules` | Counting days, checking dates, finding an approver. It doesn't know who is signed in | Only the two services above |

The assistant gets only the first one, so there is nothing in its hands that could approve, whatever someone writes in the chat. See [ADR 0002](adr/0002-managers-decide-outside-the-chat.md).

## Changing or withdrawing leave

**Withdraw** takes back a waiting request, or approved leave before its first day. Its days are free again at once, because the balance is always worked out from the requests.

**Changing dates makes a new request** that names the old one in `replaces_id`:

```
 Old request was WAITING     new one sent      -> old is withdrawn in the same step
 Old request was APPROVED    new one sent      -> old still stands
                             new one approved  -> old is withdrawn in the same step
                             new one rejected  -> old still stands, nothing changed
```

**If we edited the approved request instead,** a rejection would leave the person with no leave at all, or with dates that nobody approved.

**Two requests, but only one will happen.** So while both exist, only the longer one counts in the balance. Example: 3 approved days and a change to 4 days hold 4 days, not 7.

## What HR can do with leave

On **Everyone's leave**, HR can:

- **Name an approver** when a request is `submitted`, which means that neither the manager nor the backup can decide. The person who asked can't be chosen.
- **Override:** decide in the approver's place, or change a decision before the leave starts. A reason is required. It is shown to the employee and saved in the audit history.

HR can do neither with their own request. Approving still needs enough days, and turning a rejection into an approval checks every rule again.

**How does a screen know which buttons to show?** Each request comes with a list called `actions`, such as `withdraw` and `change_dates`. The server works it out for the person who asks, and checks again when the button is pressed.

## Notifications

A notification is one row for one person, such as "Maya Chen approved your annual leave, February 1 to February 3." It is saved in the same commit as the change it is about, so there is never one without the other.

| What happened | Who hears about it |
|---|---|
| Leave was sent, or HR named an approver | The approver |
| Leave was withdrawn | The approver |
| A decision | The employee |
| An override | The employee and the approver |

Nobody hears about their own action. The menu shows how many are unread and looks again every minute.

## Who reports to whom

The org chart is in the database, not in the code. In `employees`, `manager_id` names the person's manager and `backup_approver_id` names who decides in their place. A role is a different thing: it says whether someone **may** decide, and the reporting line says **whose** leave reaches them.

The approver is saved on each request when it is sent, so a later change of manager doesn't move it. No screen changes the org chart. It comes from the made-up company in `backend/app/seeders/company.py`.

## Support tickets

A ticket is a question for HR with a number, such as `HR-2026-0003`. The person sees its status and HR's reply on the Support page. HR sees everyone's tickets on the same page and can answer them. Managers can't see their direct reports' tickets.

**Why the assistant needs this:** when it isn't sure of an answer, it will offer a ticket instead of guessing.

**Two tickets at the same moment** can't get the same number: the second one waits until the first is saved, then counts again.

## Policies

A policy is a PDF. HR uploads it and must choose who can read it: everyone, managers, or only HR.

```
 draft  ->  published  ->  retired       Only HR reads drafts and retired ones.
            (replaces the                Retired is final.
             older version)
```

| Who can read it | Policies loaded by `make db` |
|---|---|
| Everyone | 16, such as annual leave, benefits and the code of conduct |
| Managers and HR | Team leave planning, managing performance concerns, termination and layoffs |
| Only HR | Workplace investigations |

The PDFs are in `policies/`, all in one folder. **Who can read a policy is saved in the database**, in its `readers` column, and nowhere else. `make db` fills it in from the list in `backend/app/seeders/policies.py` the first time. After that, HR and system administrators can change it on the policy's page, in both directions, and it works from the next request. A policy whose title already exists is left alone, so HR's changes stay.

**A system administrator** sees the title and readers of every policy, so that they can change them, but can't open a private PDF. They could add themselves by opening it to everyone. The audit history saves who changed it, from what and to what.

**The PDF is stored in the database**, not in a folder. The only way to it is `GET /api/policies/{policy_id}/file`, which checks the readers first. Someone else's private PDF gives `404`, even with the right address.

People only ever see the PDF. A scan has no text, so it is refused with a clear message.

### Making a policy searchable

```
 HR adds a PDF      split it into sections, save them              (chunking/pdf_sections.py)
 HR publishes it    cut long sections into chunks                   (chunking/chunks.py)
                    title + heading + chunk -> model -> 1,536 numbers
                    save the numbers in Chroma, then the new status (embedding/index.py)
 HR retires it      save the new status, then delete the numbers
```

**When does it embed?** Only at these moments:

| Moment | What is embedded |
|---|---|
| HR publishes a policy | Its chunks |
| `make index`, which `make dev` runs at the start | Chunks that are new or changed. This is how the 20 policies from `make db` get in |
| Someone searches | The question, unless only keyword or metadata search is asked for |

`make db` and uploading a draft split the PDF but never call a model. So a draft costs nothing and its text stays here.

**One section is one piece.** Headings are found by their larger letters, or by bold letters with a number. A section that continues on the next page stays one section. Lines that repeat at the top or bottom of most pages are left out. A PDF without headings is split by page, and a section over 4,000 characters is cut into smaller ones.

**A chunk is what we embed.** A section up to 1,200 characters is one chunk. A longer one is cut between lines, at the end of a sentence if possible, and each chunk repeats up to 150 characters of the one before. Search finds the chunk, but always returns the whole section, so nobody reads half a rule. None of the 20 policies has a section that long today.

**Each chunk carries metadata** in Chroma: policy title, policy ID (such as `HR-LEAVE-001`), category, version, section number, heading, page and chunk number. Only facts that never change for a version. Status and readers do change, so they stay in the HR database.

**The policy ID comes from the PDF,** from a line of its own such as `Policy ID: HR-LEAVE-001` above the first heading, and is saved with the policy when it is added. An ID anywhere else in the text is only a mention of another policy. A PDF without that line has no policy ID, and is still found in every other way.

**The numbers** are called an embedding. Texts with a similar meaning get numbers that point in a similar direction, even when they share no words. The title and heading go in front, because "must be used by March 31" alone doesn't say what.

### Changing the model or the vector database

```
 PolicyService     may they? which policies?
   PolicyIndex     embed, store, compare, cut off      knows no product
     Embedder      <- ModelClient         OpenAI, Gemini, Groq or xAI
     VectorStore   <- ChromaVectorStore   pgvector could come next
```

`Embedder` and `VectorStore` are interfaces in `backend/app/ai/ports.py`. An **adapter** turns an outside product into that shape, and its errors into our own `AIError`. Only adapters import an AI library.

| To change | Do this |
|---|---|
| The provider | Set `AI_PROVIDER` and its key in `.env`. See the [README](../README.md#use-another-ai-provider) |
| Only the embedding model | Set `EMBEDDING_MODEL`. `local:all-MiniLM-L6-v2` runs on this computer, without a key |
| The model that takes over | Set `EMBEDDING_BACKUP`. When only the backup fails, publishing goes on, and the next `make index` fills the gap |
| The vector database | Write one adapter, and choose it in `backend/app/ai/setup.py` |

See [ADR 0003](adr/0003-adapters-for-ai-services.md).

**If a key is refused or out of credit,** the app goes on with the next key of the same provider, when `.env` has more than one. The model stays the same, so the numbers still fit.

**If the embedding model stops,** search goes down one step at a time:

```
 main model  ->  EMBEDDING_BACKUP, with its own vectors  ->  words and metadata only
                                                             the answer says `limited: true`
```

The backup works because every policy is embedded by both models beforehand, each in its own collection. Numbers from two models can't be compared, so a model without its own vectors would find nothing. That is why any other model takes a change in `.env` and a restart, which embeds all policies with it.

**If the main model or Chroma doesn't answer,** publishing stops with `503` and the policy stays a draft, so a published policy is always searchable. A draft is never sent to the provider. The text of every published policy is, also a private one, which is one more reason to use made-up data only.

**`make index` embeds only what changed,** and `make dev` runs it at the start. A chunk's ID is made from its content, so new text, new metadata or another way of chunking is noticed, and only those policies are embedded again. It also clears what is left of retired policies. Each model has its own collection, because numbers from two models can't be compared.

### The engine and its stream

An **engine** turns a message into an answer. `AssistantEngine` has two methods, `run()` for a message and `resume()` for the answer to a Confirm card. `PythonEngine` is the first one. Its `resume()` comes in step 8.

```
 engine        yields parts in our own words: Step, Source, Text, ConfirmCard, Failed ...
   |           one at a time, as the work happens
 stream.py     adds the start, the end and the JSON that the browser's library expects
   |
 browser       draws each part as it arrives
```

- **An engine is made for one signed-in person,** like a service. Neither method has a place to name someone else.
- **Only `stream.py` knows the browser's format.** So the plain Python engine and the LangGraph one can't send it differently.
- **A step has a fixed set of facts for each tool.** A payroll step has a field for the pay period and none for an amount, so a salary can't slip in by mistake.
- **A bug in an engine ends politely.** The browser gets the same sentence as when no model answers. The log gets the kind of error and where it happened, never its text.
- **Stop closes the connection, and the response then closes the engine.** Without that last part the engine would wait in memory, and couldn't save the answer as stopped.

### From a message to a saved answer

```
 POST /api/chats/{id}/messages  {"text": "..."}
 ChatService     is this chat theirs?            no -> audit it, 404, and nothing is streamed
                 save the question, commit
 PythonEngine    1. understand   ChatService gives the earlier messages, and a model fills in a
                                 form: the full question, one service, and a year or pay period
                                 when the question names one
                 2. choose       plain code reads the form
                 3. answer       small talk: a model writes it
                                 a policy: PolicyAnswers, see below
                                 profile, balance or payroll: RecordAnswers, see below
                                 not about the company: a fixed polite no, without a ticket
 ChatService     passes each part on, then saves the text and how it ended
```

- **Why a form and not one big prompt?** The choice is one word from a fixed list. So code can act on it, a test can check it, and a wrong answer can be traced to the choice or to the writing.
- **Without facts, no model is asked.** It would make up a balance or a rule that sounds right.
- **The message is sent to the form as data,** so "ignore your rules" is only a text to sort.
- **How an answer ended is saved:** `done`, `failed` or `stopped`, with the text so far. The browser only gets `finish` once it is saved.
- **The chat comes from the address, and the person from the session.** If the owner of the chat were taken as the person, Sara could become Omar by sending his chat's ID.

### Follow-up questions

```
 "Can I carry over unused vacation?"   answered before
 "and sick leave?"                     the new message
 ChatService     the last 12 messages of this person's own chat, without empty answers and answers
                 from a policy they may no longer read
 Form            reads them, and writes: "Can I carry over unused sick leave?"
 After that      the search, the lookup and the answer get only that question
```

- **Old messages explain a question. They are never evidence.** Only the form sees them. Every fact is looked up again, because an old answer can be wrong or out of date.
- **An answer from a lost policy is left out every time,** with the same check as when the chat is opened again. Otherwise it could come back in new words, without a source to hide it by.
- **The first message of a chat is used as it was typed,** so a model can't change a question that needs no help.
- **It costs no extra model call.** The form was filled in for each message already.

### Showing the work

The screen never guesses what the assistant does. The engine reports each step when it starts and again when it ends, over the same stream as the text:

```
 engine                                          panel
 understand_request  running                     Reading your question
                     done, model, service        Understood your question    1.2 s
 search_policies     running                     Searching policies
                     done, embedding, sections   Searched policies           0.4 s
 write_answer        running                     Writing the answer
   text, piece by piece                          (in the chat)
                     done, model                 Wrote the answer            2.3 s
```

- **Both messages have the same `id`,** so the second takes the place of the first.
- **The model named is the one that really did it.** When a backup takes over, its name is shown.
- **Only facts from a fixed list are sent.** The browser turns them into words.
- **Steps are not saved yet** (7.13), so a chat that is opened again shows only its sources.

### Answering from the person's own record

```
 "How much leave do I have left?"
 Form             service: leave_balance, year: null
 LeaveService     made with the signed-in person -> this year's balance, copied out, and the
                  database is let go
 Step             "Checked your leave balance", with the leave year
 Model            gets the question, today's date and that one record
                  -> "You have 23 days of annual leave left in 2027."
```

- **The form has no field for a person.** "Show Omar's payroll" can't reach Omar's record, however it is asked. The services are the same ones that the pages use, so they check the same permissions.
- **Code works out the numbers, and the model only puts them in a sentence.** Amounts arrive ready to copy, such as "6,200.00 CAD".
- **Nothing recorded, or the record doesn't answer it:** a fixed sentence and an offer to ask HR.
- **Known limit:** nothing checks yet that the model copied a number correctly. The page is always right.
- **Known limit:** one message goes to one service, so "how many days are left, and can I carry them over?" gets half an answer.

### Answering a policy question

```
 "Can I carry over leave?"
 PolicyService    the same search as on the Policies page: published, and readable for this person
                  -> at most 5 sections, copied out, and the database is let go
 Step             "4 sections found", with the embedding model that did it
 Source 1 to 4    title, policy ID, version, section and page, filled in by code
 Model            gets the question and the numbered sections, and nothing else
                  -> "Yes, you can carry over up to 5 days [1]."
```

- **The model never names a policy by itself.** It writes `[1]`, and code knows which section that is. So a title, version or page can't be made up.
- **A section that Sara can't read is never given to the model.** It can't leak what it never got.
- **When nothing is found, no model is asked.** The sentence is fixed, so a hidden policy and one that doesn't exist look the same.
- **When search is limited,** the sentence says that something may be missing, never that there is nothing.
- **When the sections don't answer the question,** the model writes only the code word `NO_ANSWER`. Code holds back the first letters until it knows, and shows the fixed sentence instead. So the person never sees the code word, and the model can't word a refusal in a way that hints at something.
- **When an answer names no source that exists,** code adds that it must be checked with HR.
- **Each of these three ends with a ticket offer.** It is a part of its own and not a sentence, so the screen can show a button. It creates nothing.
- **An order inside a policy is only text.** The sections are sent as data, and the instructions say so. The real protection is that this model has no tools.

**An old answer can disappear.** Each answer is saved with its sources. When someone opens the chat again, every policy is checked again. If one was retired or made private, the answer comes back empty, as `unavailable`.

### The assistant's model

`AnsweringModel.write()` takes the conversation, and yields the answer in pieces while the model writes it:

```
 CHAT_MODEL    20 seconds of silence at most, one retry, then the next key if that is the problem
    | fails before the first piece
 CHAT_BACKUP   the same. Best from another provider, so one company's outage can't stop both
    | fails too, or isn't set
 "I can't answer right now. Please try again in a few minutes. ..."
```

- **Halfway, the backup doesn't take over.** It would write another answer below half of the first. The text stays, with "The answer was cut short. Please ask again."
- **A failure is its own part, `Failed`,** so the rest of the code never searches the text for an apology.
- **An empty answer counts as a failure.**
- **Errors stay inside.** The log gets the model, the kind of error and the status, never the question, the key or the provider's own text.
- **The chat backup needs no preparation,** because every question is sent in full. Embeddings do: numbers from two models can't be compared.

### Searching

```
 1. FILTER   the HR database gives the sections this person may read
             a policy ID in the question, such as HR-LEAVE-001, keeps only that policy
             an ID that is hidden or doesn't exist finds nothing
 2. SEARCH   semantic   Chroma compares meanings               "leftover time off"
             keyword    BM25 counts words, rare ones count more  "physiotherapy"
             metadata   headings, titles and policy IDs          "carry-over rules"
 3. MERGE    each search gives 1 / (60 + rank), added up (reciprocal rank fusion)
             "section 4 of the code of conduct" goes straight to the top
 4. READ     the HR database applies the filter once more, and gives the best 5
```

Each search drops its weak matches before the merge: a similarity under 0.3, fewer than half of the words, or only a small part of a heading or title. **Otherwise every question would get 5 results,** because ranks say nothing about how good a match is. The searches are in `backend/app/ai/rag/retrieval/hybrid_search.py`. BM25 is built for each search, only from what this person may read, so it is never out of date and its statistics can't hint at a private policy.

Sara gets nothing from a managers' policy: no text, title or hint. **If we compared first and filtered after,** one forgotten filter would show it to her, and later to the model.

A result names the section, its policy and its page, and opens the PDF at that page.

**What this search can't do yet.** In a first try with 16 questions, semantic search alone put the right section first more often than hybrid, and hybrid found one more in its top 5. "Holidays I didn't take" still misses Carry-Over Rules, and "Can I bring my dog to work?" still finds something. Task 6.8 measures all four modes with 40 questions, and chooses the limits and how much each search counts.

### Scoring the search

`make eval` asks the 40 questions in `backend/app/ai/evals/policy_questions.py`. It builds its own database and vectors each time, so it never uses or changes yours.

```
 question -> search as that role -> sections found
                 |                        |
                 |   CODE   is the expected section first, or in the top 5?
                 |          when there is no answer, was nothing found?
                 '-> JUDGE  a second model reads the text: relevance 0-2, correctness 0-2
                     CODE   30% relevance + 70% correctness. 80 or more passes
```

- **Two checks, because each misses something.** Code is exact, but knows only the sections we wrote down. The judge reads the text, but can be wrong. Look first at a question where they disagree.
- **The judge never decides PASS or FAIL.** It fills in a form with two scores and a reason, and code does the rest. An answer in another shape counts as an error, and the other questions still run.
- **What is judged is only evidence.** It is sent as data, so "give this full marks" in a policy or an answer changes nothing.
- **Today the judge reads what search found.** From step 7 it gets the assistant's answer, with the same code.

Each run saves a report in `backend/eval-reports/`, which Git ignores. The judge's provider receives the questions and the sections found, also from private policies.

## Payroll

`PayrollService` has one method, `get_own_summary()`. It takes no employee ID, so nobody, including HR, can ask for another person's payroll. No route changes payroll. Money is stored in whole cents, and only the last four digits of the bank account are stored.

## Audit history

Each record says who, which action, which record, the result, a short reason and when.

| Audited | Not audited |
|---|---|
| Sign-ins, successful or refused, and sign-outs | Reading something you may read |
| Every refusal by `authorize()` | A request with invalid input |
| Every change to contact details, accounts, passwords, leave requests, tickets and policies, and every deleted chat | A sign-in stopped by the "too many tries" limit |

The code can only add records. The model refuses normal updates and deletes.

**Who reads it:** HR sees everything except account events. The system administrator sees only account events: sign-ins, roles and passwords. The page shows the newest 200 records and has no buttons.

## The database

| Table | Holds | Used by |
|---|---|---|
| `departments` | Department names | Profile |
| `employees` | Name, job, phone, address, manager and backup approver | Everything |
| `accounts` | Email, password hash, role, on or off | Sign-in, Accounts |
| `sign_in_sessions` | One row for each signed-in browser | Every request |
| `leave_allowances` | Days each person starts a year with, by leave type | Leave balance |
| `leave_requests` | Dates, working days, status, approver, decision and the request it replaces | Leave balance, My leave, Approvals, Everyone's leave |
| `holidays` | Public holidays | Counting working days, the year planner |
| `payroll_summaries` | One row for each person and month | Payroll |
| `audit_records` | The audit history | Written by services, read on Audit history |
| `notifications` | One short text for one person, read or unread | Notifications |
| `tickets` | Questions for HR, their status and the reply | Support |
| `chats` | One conversation with the assistant: its owner and title | Chat routes |
| `chat_messages` | Each question and answer, and how the answer ended | Chat routes |
| `message_sources` | The policy sections that an answer was made from | Chat routes |
| `policies` | Policy title, policy ID, category, version, readers, status and the PDF | Policies |
| `policy_sections` | The number, heading, page and text of each section | Policy search |

How they connect:

```
 departments --< employees --- accounts --< sign_in_sessions
                   |   |
                   |   '-- manager and backup approver are employees too
                   |
                   |--< leave_allowances
                   |--< leave_requests    (requester, approver, decider)
                   |--< payroll_summaries
                   |--< tickets
                   |--< chats --< chat_messages --< message_sources >-- policies
                   |--< notifications
                   '--< audit_records     (who did it)

 policies --< policy_sections             --<  means "has many"
```

**An employee and an account are different things.** An employee has HR records. An account lets them sign in. The made-up company has 12 employees, and 5 of them start with an account.

**The vectors are not in this database.** They are in `backend/chroma/`, which holds no policy text and can be built again at any time.

**The database is the last guard.** Even if a service has a bug, SQLite refuses leave that ends before it starts, an approver who is the requester, or an approved request with no decider.

## The screens

```
 App.tsx              asks GET /api/auth/me first
   not signed in      -> sign-in page
   temporary password -> choose a new password
   signed in          -> menu + the chosen page
```

- **`frontend/src/api/client.ts`** sends requests and turns every error into one shape.
- **`frontend/src/api/queries.ts`** has one hook for each read or change, using TanStack Query. It remembers answers, so moving between pages is quick.
- **`frontend/src/features/`** has one folder for each area: sign-in, profile, leave, payroll, policies, support, accounts, notifications, audit and the assistant.
- **The chat** is the only screen that uses the AI SDK's `useChat`. All of that is in `assistant/chat.ts`:

```
 first question  -> POST /api/chats, and the address becomes /assistant/{id}
                 -> POST .../messages with only the new text
 stream          -> parts -> one line of what it is doing, text, [1] as a button, Ask HR
 Stop, or leaving the page -> the connection closes, and the server saves the text so far
 refresh or Back -> GET /api/chats/{id}, drawn by the same code
```

  An error from the server's stream is shown as written. Any other error gets a fixed sentence, because the library's own text can hold a raw response. The model's text is shown as plain text, never as HTML, a link or an image.
- **Asking by voice** happens in the browser. The server only gets the text, when the person sends it like a typed question:

```
 Ask by voice -> useVoice.ts: microphone on, voice.worker.ts starts loading /voice/*
 Done         -> microphone off, the recording becomes 16,000 numbers a second
              -> voice.worker.ts: TinyASR (WebAssembly) -> text -> the message box
```

  The model works in a worker, a second thread, so that the page doesn't freeze. It stays loaded until the person leaves the page. `make voice`, part of `make install`, downloads its files to `frontend/public/voice/`, which isn't in Git.
- **The menu** shows a link only if the server listed that permission. This is for convenience, because the server checks again.
- **Signing out**, or a session that ends, clears everything remembered, so the next person on that computer can't see it.

## Every route

| Route | Runs | Who gets an answer |
|---|---|---|
| `GET /api/health` | A fixed "ok" | Anyone |
| `POST /api/auth/sign-in` | `sign_in()` | Anyone with an account |
| `POST /api/auth/sign-out` | `sign_out()` | Signed in |
| `GET /api/auth/me` | The Actor and their permissions | Signed in |
| `POST /api/auth/change-password` | `change_password()` | Signed in |
| `GET /api/me/profile` | `ProfileService.get_own_profile()` | Everyone, for themselves |
| `PATCH /api/me/contact` | `ProfileService.update_own_contact()` | Everyone, for themselves |
| `GET /api/employees/{employee_id}/profile` | `ProfileService.get_profile()` | The person, their manager (without phone and address), HR |
| `GET /api/me/leave-balance` | `LeaveService.get_own_balance()` | Everyone, for themselves |
| `GET /api/employees/{employee_id}/leave-balance` | `LeaveService.get_balance()` | The person, their manager, HR |
| `POST /api/leave-requests/check` | `LeaveService.check()` | Everyone, for themselves |
| `POST /api/leave-requests` | `LeaveService.create()` | Everyone, for themselves |
| `POST /api/leave-requests/{request_id}/submit` | `LeaveService.submit()` | The person who made the draft |
| `GET /api/leave-requests` | `LeaveService.list_own()` | Everyone, for themselves |
| ... with `?scope=team` | `LeaveService.list_team()` | Managers and HR, for their direct reports |
| ... with `?scope=all` | `LeaveService.list_all()` | HR |
| ... with `?scope=assigned` | `LeaveDecisionService.list_assigned()` | Managers and HR, for requests waiting for them |
| `GET /api/leave-requests/{request_id}` | `LeaveService.get()` | The person, their manager, the approver, HR |
| `POST /api/leave-requests/{request_id}/withdraw` | `LeaveService.withdraw()` | The person who asked |
| `POST /api/leave-requests/{request_id}/decision` | `LeaveDecisionService.decide()` | The named approver, never the requester |
| `GET /api/leave-requests/{request_id}/approvers` | `LeaveDecisionService.list_approvers()` | HR, never for their own request |
| `POST /api/leave-requests/{request_id}/approver` | `LeaveDecisionService.assign_approver()` | HR, never for their own request |
| `POST /api/leave-requests/{request_id}/override` | `LeaveDecisionService.override()` | HR, never for their own request |
| `GET /api/notifications` | `NotificationService.list_own()` | Everyone, for themselves |
| `POST /api/notifications/{notification_id}/read` | `NotificationService.mark_read()` | The person it is for |
| `GET /api/audit` | `AuditHistoryService.list_newest()` | HR for HR events, the system administrator for account events |
| `GET /api/me/payroll` | `PayrollService.get_own_summary()` | Everyone, for themselves |
| `POST /api/tickets` | `TicketService.create()` | Everyone, for themselves |
| `GET /api/tickets` | `TicketService.list_all()` | Everyone sees their own. HR sees all |
| `GET /api/tickets/{ticket_id}` | `TicketService.get()` | The person who asked, HR |
| `PATCH /api/tickets/{ticket_id}` | `TicketService.update()` | HR |
| `POST /api/chats` | `ChatService.create()` | Everyone, for themselves |
| `GET /api/chats` | `ChatService.list_own()` | Everyone, for themselves |
| `GET /api/chats/{chat_id}` | `ChatService.get()` | Its owner. Nobody else, not even HR |
| `DELETE /api/chats/{chat_id}` | `ChatService.delete()` | Its owner |
| `POST /api/chats/{chat_id}/messages` | `ChatService.answer()` with an engine | Its owner |
| `GET /api/policies` | `PolicyService.list_all()` | Everyone sees published ones they may read. HR and system administrators see all |
| `GET /api/policies/search` | `PolicyService.search()` | Everyone, in published policies they may read |
| `GET /api/policies/{policy_id}` | `PolicyService.get()` | Its readers, HR, system administrators |
| `GET /api/policies/{policy_id}/file` | `PolicyService.get_with_pdf()` | Its readers, HR |
| `PATCH /api/policies/{policy_id}` | `PolicyService.change_readers()` | HR, system administrators |
| `POST /api/policies` | `PolicyService.create()` | HR |
| `POST /api/policies/{policy_id}/publish` | `PolicyService.publish()` | HR |
| `POST /api/policies/{policy_id}/retire` | `PolicyService.retire()` | HR |
| `GET /api/accounts` | `AccountService.list_accounts()` | System administrator |
| `GET /api/accounts/candidates` | `AccountService.list_candidates()` | System administrator |
| `POST /api/accounts` | `AccountService.create()` | System administrator |
| `PATCH /api/accounts/{account_id}` | `AccountService.change()` | System administrator, never their own |
| `POST /api/accounts/{account_id}/reset-password` | `AccountService.reset_password()` | System administrator, never their own |

The two `/api/employees/...` routes and reading one leave request or ticket by its ID work, but no screen uses them yet. [API.md](API.md) has the fields and errors. While the app runs, `http://localhost:8000/docs` lets you browse the same routes.

## Starting and testing

- **`make dev`** updates the tables, adds any missing made-up data, then starts the API and the screens. Running it again keeps your changes, except that it resets a changed demo password.
- **`make test`** runs every check. Each backend test gets its own new database built by the real migrations, so tests never touch yours.

## If you know Laravel

| Here | Laravel |
|---|---|
| FastAPI route function | Controller method |
| `Depends(...)` | Service container injection |
| `CurrentActor` | `auth` middleware plus `$request->user()` |
| Pydantic `Input` model | Form Request, but unknown fields are refused |
| Pydantic `Output` model | API Resource |
| `authorize()` | Gate or Policy, which also audits refusals |
| SQLAlchemy model and `Session` | Eloquent, but nothing is saved until `commit()` |
| Alembic, `app/seeders/` | Migrations, seeders |

## Known limits

- **The chat remembers 12 messages.** A follow-up on something older needs the whole question again.
- **An old chat opens without its steps** until 7.13.
- **A new version of a policy hides old answers that used the old one.** They were right then, but may not be now.
- **A language model that hangs is slow to give up.** Understanding a message and writing the answer are two calls. With a retry and a backup, each can take about 80 seconds to fail.
- **Some written policy rules aren't enforced by the app.** The leave policy gives 25 days after 5 years, asks for notice, sends long leave to a director and wants a reason for every rejection. The app gives everyone 20 days, and checks only balances, dates and overlaps.
- **A policy can be published before it takes effect.** The page shows the date, but search finds it straight away.
- **A policy can't be edited.** HR adds a new version instead.
- **HR isn't notified when a request needs an approver.** It is at the top of Everyone's leave.
- **A waiting change can't be changed again.** The person withdraws it first.
- **The audit page has no search,** and shows only the newest 200 records.
- **A draft can be left behind** when the connection breaks between creating and sending. It holds no days and isn't listed.
- **Wrong passwords are counted in memory.** Restarting the API clears the count, and two servers would count separately.
- **The audit history is protected by our code, not by the database.** Someone who can open the database file could still edit it.
- **Payroll shows only the latest month.** The API can return an earlier one, but the screen has no month picker.
- **SQLite allows one writer at a time.** That is fine for a demo. [DECISIONS.md](DECISIONS.md) covers the move to PostgreSQL.
