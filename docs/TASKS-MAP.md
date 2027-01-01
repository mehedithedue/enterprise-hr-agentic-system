# Task map

[TASKS.md](TASKS.md) as diagrams, as it was on 1 January 2027. **65 of 131 tasks are done**, not counting the later move to PostgreSQL. **Next: 7.5, check sources with code.**

`TASKS.md` is the real list. Tick tasks there first, then update this page.

**Contents**

1. [Progress](#1-progress): every step, what is done and what is left
2. [How it works today](#2-how-it-works-today): the system, a request, a question, search, leave and the database
3. [What comes next](#3-what-comes-next): leave by chat, scoring, MCP, specialists and LangGraph
4. [Every task](#4-every-task): each task and how you know it is finished
5. [Requirements](#5-requirements): rules, journeys, measures and demo items

| In the diagrams | Means |
|---|---|
| ✓ on solid petrol | Done |
| ○ on light petrol | Started |
| ○ with a thick petrol border | Next |
| ○ with a dashed border | Not done yet |
| Grey | A question, a person or a result |

## 1. Progress

| Step | Main goal | Progress | Done |
|---|---|---|---|
| 1 | Agree on the rules: who may do what | `██████████` | 5 of 5 |
| 2 | Make the project run with one command | `██████████` | 8 of 8 |
| 3 | Let people sign in and see only their own data | `██████████` | 8 of 8 |
| 4 | Build a working HR app without AI | `██████████` | 19 of 19 |
| 5 | Add the leave extras | `██████████` | 7 of 7 |
| 6 | Find the right policy section for a question | `██████░░░░` | 9 of 14 |
| 7 | Answer questions in a chat, with sources | `█████░░░░░` | 9 of 18 |
| 8 | Ask for leave through the chat, after Confirm | `░░░░░░░░░░` | 0 of 10 |
| 8B | Score the whole run, not only the answer | `░░░░░░░░░░` | 0 of 8 |
| 9 | Share payroll through an MCP server | `░░░░░░░░░░` | 0 of 5 |
| 10 | Split the assistant into specialists | `░░░░░░░░░░` | 0 of 7 |
| 11 | Attack it and fix what breaks | `░░░░░░░░░░` | 0 of 6 |
| 12 | Measure it and give the demo | `░░░░░░░░░░` | 0 of 6 |
| 13 | Learn LangGraph with small examples | `░░░░░░░░░░` | 0 of 4 |
| 14-17 | Rebuild the AI layer in LangGraph | `░░░░░░░░░░` | 0 of 4 |
| 18 | Compare plain Python with LangGraph | `░░░░░░░░░░` | 0 of 2 |

### Step by step

Follow the middle column. The left side is done, and the right side is still to do.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":240},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart TB
  subgraph r1[" "]
    direction LR
    d1["✓ Done: 5<br/>Roles, leave statuses, API and test plan"]:::done
    m1["<b>✓ Step 1</b><br/>Agree on the rules: who may do what<br/>5 of 5"]:::done
    l1["✓ Nothing left"]:::done
    d1 --- m1 --- l1
  end
  style r1 fill:none,stroke:none
  subgraph r2[" "]
    direction LR
    d2["✓ Done: 8<br/>Backend, database, made-up people, frontend, tests"]:::done
    m2["<b>✓ Step 2</b><br/>Make the project run with one command<br/>8 of 8"]:::done
    l2["✓ Nothing left"]:::done
    d2 --- m2 --- l2
  end
  style r2 fill:none,stroke:none
  r1 --> r2
  subgraph r3[" "]
    direction LR
    d3["✓ Done: 8<br/>Login, one permission check, audit history, accounts"]:::done
    m3["<b>✓ Step 3</b><br/>Let people sign in and see only their own data<br/>8 of 8"]:::done
    l3["✓ Nothing left"]:::done
    d3 --- m3 --- l3
  end
  style r3 fill:none,stroke:none
  r2 --> r3
  subgraph r4[" "]
    direction LR
    d4["✓ Done: 19<br/>Leave, approvals, payroll, tickets, policies"]:::done
    m4["<b>✓ Step 4</b><br/>Build a working HR app without AI<br/>19 of 19"]:::done
    l4["✓ Nothing left"]:::done
    d4 --- m4 --- l4
  end
  style r4 fill:none,stroke:none
  r3 --> r4
  subgraph r5[" "]
    direction LR
    d5["✓ Done: 7<br/>Withdraw, change dates, HR override, notifications, team leave"]:::done
    m5["<b>✓ Step 5</b><br/>Add the leave extras<br/>7 of 7"]:::done
    l5["✓ Nothing left"]:::done
    d5 --- m5 --- l5
  end
  style r5 fill:none,stroke:none
  r4 --> r5
  subgraph r6[" "]
    direction LR
    d6["✓ Done: 9<br/>Split PDFs, embeddings, hybrid search, private policies stay hidden"]:::done
    m6["<b>○ Step 6</b><br/>Find the right policy section for a question<br/>9 of 14"]:::part
    l6["○ Left: 5<br/>Difficult samples, second person checks the questions, tuning, re-ranking, backups"]:::todo
    d6 --- m6 --- l6
  end
  style r6 fill:none,stroke:none
  r5 --> r6
  subgraph r7[" "]
    direction LR
    d7["✓ Done: 9<br/>Model, workflow, policy answers, own records, chat screen, live steps"]:::done
    m7["<b>○ Step 7</b><br/>Answer questions in a chat, with sources<br/>9 of 18"]:::next
    l7["○ Left: 9<br/>Check sources, follow-ups, service test, salary and policy privacy, legal and medical, traces, open anywhere, old chats"]:::todo
    d7 --- m7 --- l7
  end
  style r7 fill:none,stroke:none
  r6 --> r7
  subgraph r8[" "]
    direction LR
    d8["Nothing done yet"]:::todo
    m8["<b>○ Step 8</b><br/>Ask for leave through the chat, after Confirm<br/>0 of 10"]:::todo
    l8["○ Left: 10<br/>Collect details, check, Confirm card, submit once, tickets, change or cancel"]:::todo
    d8 --- m8 --- l8
  end
  style r8 fill:none,stroke:none
  r7 --> r8
  subgraph r8B[" "]
    direction LR
    d8B["None finished<br/>The judge and make eval are started"]:::todo
    m8B["<b>○ Step 8B</b><br/>Score the whole run, not only the answer<br/>0 of 8"]:::todo
    l8B["○ Left: 8<br/>Test cases, code checks, the judge, a score report"]:::todo
    d8B --- m8B --- l8B
  end
  style r8B fill:none,stroke:none
  r8 --> r8B
  subgraph r9[" "]
    direction LR
    d9["Nothing done yet"]:::todo
    m9["<b>○ Step 9</b><br/>Share payroll through an MCP server<br/>0 of 5"]:::todo
    l9["○ Left: 5<br/>Build it, pass identity safely, use it, handle failure"]:::todo
    d9 --- m9 --- l9
  end
  style r9 fill:none,stroke:none
  r8B --> r9
  subgraph r10[" "]
    direction LR
    d10["Nothing done yet"]:::todo
    m10["<b>○ Step 10</b><br/>Split the assistant into specialists<br/>0 of 7"]:::todo
    l10["○ Left: 7<br/>Policy, leave and payroll specialists, and a supervisor"]:::todo
    d10 --- m10 --- l10
  end
  style r10 fill:none,stroke:none
  r9 --> r10
  subgraph r11[" "]
    direction LR
    d11["Nothing done yet"]:::todo
    m11["<b>○ Step 11</b><br/>Attack it and fix what breaks<br/>0 of 6"]:::todo
    l11["○ Left: 6<br/>Other people's data, prompt injection, broken services"]:::todo
    d11 --- m11 --- l11
  end
  style r11 fill:none,stroke:none
  r10 --> r11
  subgraph r12[" "]
    direction LR
    d12["Nothing done yet"]:::todo
    m12["<b>○ Step 12</b><br/>Measure it and give the demo<br/>0 of 6"]:::todo
    l12["○ Left: 6<br/>Final numbers, test with people, limits, handover"]:::todo
    d12 --- m12 --- l12
  end
  style r12 fill:none,stroke:none
  r11 --> r12
  subgraph r13[" "]
    direction LR
    d13["Nothing done yet"]:::todo
    m13["<b>○ Step 13</b><br/>Learn LangGraph with small examples<br/>0 of 4"]:::todo
    l13["○ Left: 4<br/>Route, pass the user, save state, pause and resume"]:::todo
    d13 --- m13 --- l13
  end
  style r13 fill:none,stroke:none
  r12 --> r13
  subgraph r14_17[" "]
    direction LR
    d14_17["Nothing done yet"]:::todo
    m14_17["<b>○ Steps 14-17</b><br/>Rebuild the AI layer in LangGraph<br/>0 of 4"]:::todo
    l14_17["○ Left: 4<br/>Tools, memory, pause and resume, specialists"]:::todo
    d14_17 --- m14_17 --- l14_17
  end
  style r14_17 fill:none,stroke:none
  r13 --> r14_17
  subgraph r18[" "]
    direction LR
    d18["Nothing done yet"]:::todo
    m18["<b>○ Step 18</b><br/>Compare plain Python with LangGraph<br/>0 of 2"]:::todo
    l18["○ Left: 2<br/>Same tests on both, then publish the result"]:::todo
    d18 --- m18 --- l18
  end
  style r18 fill:none,stroke:none
  r14_17 --> r18
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### What is waiting, and for what

Only the waits that `TASKS.md` names. Otherwise the order is step 7, 8, then 8B.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  t7_5["○ 7.5 Check sources with code"]:::next
  t6_8["○ 6.8 Tune the search"]:::todo
  t6_13["○ 6.13 Try re-ranking"]:::todo
  t6_14["○ 6.14 Check the backups in depth"]:::todo
  t6_7["○ 6.7 Write 40 test questions"]:::todo
  t6_2["○ 6.2 Add difficult samples"]:::todo
  t11_2["○ 11.2 Try prompt injection"]:::todo
  t7_9["○ 7.9 Test service choice"]:::todo
  t8B_1["○ 8B.1 Write the test cases"]:::todo
  t7_13["○ 7.13 Save traces"]:::todo
  t7_17["○ 7.17 Show old chats"]:::todo
  t8B_4["○ 8B.4 Build the judge"]:::todo
  p(["A second person checks them"]):::plain
  t7_5 --> t6_8 --> t6_13
  t7_5 --> t6_14
  p --> t6_7
  t6_2 -->|planted instruction| t11_2
  t7_9 -->|same requests| t8B_1
  t7_13 -->|saved steps| t7_17
  t7_13 -->|a trace to judge| t8B_4
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

## 2. How it works today

### The whole system

Follow it from top to bottom. The HR pages skip the assistant, but both meet the same safety checks and the same services.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":180},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart TB
  subgraph L1["People"]
    direction LR
    a1["<b>Employee</b><br/>Own records and requests"]:::plain
    a2["<b>Manager</b><br/>Approves assigned leave"]:::plain
    a3["<b>HR administrator</b><br/>Policies, tickets, overrides"]:::plain
    a4["<b>System administrator</b><br/>Accounts and roles"]:::plain
    a1 ~~~ a2 ~~~ a3 ~~~ a4
  end
  pg["✓ <b>HR pages</b><br/>Profile, leave, approvals, payroll, policies, support, accounts, audit"]:::done
  ch["✓ <b>Assistant chat</b><br/>Live steps, sources, Stop"]:::done
  subgraph L3["Assistant engine, plain Python"]
    direction LR
    e1["✓ <b>Understand</b><br/>A model fills in a form"]:::done
    e2["✓ <b>Choose</b><br/>Code picks one service"]:::done
    e3["✓ <b>Answer</b><br/>Only from what was found"]:::done
    e4["○ <b>Check sources</b><br/>7.5"]:::next
    e5["○ <b>Save the trace</b><br/>7.13"]:::todo
    e1 --> e2 --> e3 --> e4 --> e5
  end
  subgraph L4["Safety checks"]
    direction LR
    s1["✓ <b>Who is it?</b><br/>From the session cookie"]:::done
    s2["✓ <b>May they?</b><br/>One permission function"]:::done
    s3["✓ <b>Write it down</b><br/>Audit history, refusals too"]:::done
    s1 --> s2 --> s3
  end
  subgraph L5["HR services, where the HR rules live"]
    direction LR
    v1["✓ <b>Policies</b><br/>Publish, read, search"]:::done
    v2["✓ <b>Profile</b><br/>Read, change contacts"]:::done
    v3["✓ <b>Leave</b><br/>Balance, request, decide"]:::done
    v4["✓ <b>Payroll</b><br/>Own summary, read-only"]:::done
    v5["✓ <b>Tickets</b><br/>Ask HR, get a reply"]:::done
    v1 ~~~ v2 ~~~ v3 ~~~ v4 ~~~ v5
  end
  subgraph L6["Data and outside services"]
    direction LR
    d1["✓ <b>HR database</b><br/>SQLite, 16 tables"]:::done
    d2["✓ <b>Chroma</b><br/>Numbers for policy search"]:::done
    d3["✓ <b>AI provider</b><br/>Chat and embedding models"]:::done
    d4["○ <b>MCP server</b><br/>Payroll, step 9"]:::todo
    d1 ~~~ d2 ~~~ d3 ~~~ d4
  end
  L1 --> pg & ch
  ch --> L3 --> L4
  pg --> L4
  L4 --> L5 --> L6
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### One request, and where it can be refused

Every page and every chat message goes through this. A refusal by permission is saved in the audit history.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart TB
  r(["The browser sends a request with its session cookie"]):::plain
  g{"A change: is it from our own site?"}:::plain
  w{"Signed in?"}:::plain
  f{"Right shape?"}:::plain
  ro{"May this role do this?"}:::plain
  re{"May they do it to this record?"}:::plain
  h{"Do the HR rules allow it?"}:::plain
  ok["✓ Save it together with its audit record, then answer with fields"]:::done
  x1["403"]:::plain
  x2["401, sign in"]:::plain
  x3["422, which field is wrong"]:::plain
  x4["403, audited"]:::plain
  x5["404, audited<br/>Nobody learns that the record exists"]:::plain
  x6["A clear reason, such as too few days left"]:::plain
  r --> g -->|yes| w -->|yes| f -->|yes| ro -->|yes| re -->|yes| h -->|yes| ok
  g -->|no| x1
  w -->|no| x2
  f -->|no| x3
  ro -->|no| x4
  re -->|no| x5
  h -->|no| x6
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### One question in the chat

Every path ends in an answer with evidence, a fixed sentence, or an offer to ask HR.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart TB
  q(["A person sends a message"]):::plain
  own{"Is it their chat?"}:::plain
  no["404, audited, and nothing is streamed"]:::plain
  sv["✓ Save the question"]:::done
  un["✓ <b>Understand</b><br/>A model fills in the request, one service, and a year or pay period. There is no field for a person"]:::done
  sr{"Which service?"}:::plain
  fi["✓ <b>Filter</b><br/>Only published policies this person may read"]:::done
  se["✓ <b>Search</b><br/>At most 5 sections"]:::done
  fo{"Anything found?"}:::plain
  wp["✓ <b>Write</b><br/>A model gets the question and those sections only"]:::done
  an{"Does it answer, with a real source?"}:::plain
  ck["○ <b>Check every source number</b><br/>7.5"]:::next
  rr["✓ <b>Look up own record</b><br/>Profile, leave balance or payroll"]:::done
  rf{"Recorded, and does it answer?"}:::plain
  rw["✓ <b>Answer from that one record</b><br/>Code gives the numbers, a model writes the sentence"]:::done
  ta["✓ <b>Small talk</b><br/>A model answers, without facts"]:::done
  po["✓ <b>Polite no</b><br/>A fixed sentence"]:::done
  ti["✓ <b>Not sure</b><br/>A fixed or added sentence, and the button Ask HR"]:::done
  en["✓ <b>Save the answer</b><br/>Text, sources, and done, failed or stopped"]:::done
  tr["○ <b>Save the trace</b><br/>7.13"]:::todo
  q --> own
  own -->|no| no
  own -->|yes| sv --> un --> sr
  sr -->|policies| fi --> se --> fo
  fo -->|yes| wp --> an
  an -->|yes| ck --> en
  fo -->|no| ti
  an -->|no| ti
  sr -->|profile, balance, payroll| rr --> rf
  rf -->|yes| rw --> en
  rf -->|no| ti
  sr -->|greeting, or a request to act| ta --> en
  sr -->|not about the company| po --> en
  ti --> en --> tr
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### The same question over time

This is what the Steps panel shows while the answer is being prepared.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
sequenceDiagram
  actor P as Sara
  participant B as Browser
  participant C as ChatService
  participant E as PythonEngine
  participant S as PolicyService
  participant L as Chat model
  P->>B: Can I carry over leave?
  B->>C: The message and the session cookie
  C->>C: Her chat? Save the question
  C->>E: Run
  E-->>B: Step: Reading your question
  E->>L: Fill in the form
  L-->>E: Service: policies
  E-->>B: Step: Searching policies
  E->>S: Find evidence
  Note over S: Filter by reader first, then search by meaning, words and metadata
  S-->>E: At most 5 sections
  E-->>B: Step done, and the sources
  E->>L: The question and the numbered sections
  loop Piece by piece
    L-->>E: Text
    E-->>B: Text
  end
  E-->>B: Step: Wrote the answer
  C->>C: Save the answer and its sources
  C-->>B: Finish
  B-->>P: Yes, up to 5 days [1]
```

### When a model fails

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart TB
  m1["✓ <b>Main model</b><br/>20 seconds of silence at most, one retry, then the next key if the key is the problem"]:::done
  h1{"Did text arrive?"}:::plain
  m2["✓ <b>Backup model</b><br/>The same limits, best from another provider"]:::done
  h2{"Did text arrive?"}:::plain
  a["The whole answer"]:::plain
  b["Keep the text, and say it was cut short"]:::plain
  s["Sorry, please try again in a few minutes"]:::plain
  m1 --> h1
  h1 -->|all of it| a
  h1 -->|only the start| b
  h1 -->|nothing| m2 --> h2
  h2 -->|all of it| a
  h2 -->|only the start| b
  h2 -->|nothing| s
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Policy search

First a policy is made searchable. Then each question searches only what that person may read.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph A["When HR publishes a policy"]
    direction TB
    p1["✓ <b>Upload a PDF</b><br/>Choose its readers"]:::done
    p2["✓ <b>Split by section</b><br/>Number, heading, page"]:::done
    p3["✓ <b>Cut into chunks</b><br/>1,200 characters, 150 overlap"]:::done
    p4["✓ <b>Embed</b><br/>A model turns text into numbers"]:::done
    p5["✓ <b>Save in Chroma</b><br/>Then the status becomes published"]:::done
    p1 --> p2 --> p3 --> p4 --> p5
  end
  subgraph B["When someone asks"]
    direction TB
    b1["✓ <b>Filter</b><br/>Published, and readable for this person. A policy ID keeps only that policy"]:::done
    b2["✓ <b>By meaning</b><br/>Chroma compares the numbers"]:::done
    b3["✓ <b>By words</b><br/>BM25, rare words count more"]:::done
    b4["✓ <b>By metadata</b><br/>Headings, titles, policy IDs"]:::done
    b5["✓ <b>Merge by rank</b><br/>1 / (60 + rank), added up"]:::done
    b6["○ <b>Tune the limits</b><br/>6.8"]:::todo
    b7["○ <b>Re-rank the best 20</b><br/>6.13, if it helps"]:::todo
    b8["✓ <b>Filter once more</b><br/>Return the best 5 sections"]:::done
    b1 --> b2 & b3 & b4 --> b5 --> b8
    b6 -.-> b5
    b5 -.-> b7 -.-> b8
  end
  A --> B
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### A leave request

Only the assigned approver or an HR override leads to `approved`. The full conditions are in [RULES.md](RULES.md#leave-request-statuses).

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
stateDiagram-v2
  [*] --> draft: employee prepares
  draft --> submitted: employee confirms
  draft --> withdrawn: employee discards
  submitted --> pending_approval: approver found, or HR assigns one
  submitted --> withdrawn: employee
  pending_approval --> approved: approver, or HR with a reason
  pending_approval --> rejected: approver, or HR with a reason
  pending_approval --> withdrawn: employee
  approved --> withdrawn: employee, or new dates approved
  approved --> rejected: HR with a reason, before it starts
  rejected --> approved: HR with a reason, before it starts
  withdrawn --> [*]
```

### The database

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
erDiagram
  direction LR
  departments ||--o{ employees : has
  employees ||--o| accounts : "signs in with"
  accounts ||--o{ sign_in_sessions : opens
  employees ||--o{ leave_allowances : "starts a year with"
  employees ||--o{ leave_requests : "asks, approves, decides"
  employees ||--o{ payroll_summaries : "is paid"
  employees ||--o{ tickets : asks
  employees ||--o{ notifications : gets
  employees ||--o{ audit_records : "did it"
  employees ||--o{ chats : owns
  chats ||--o{ chat_messages : holds
  chat_messages ||--o{ message_sources : "is based on"
  policies ||--o{ message_sources : supports
  policies ||--o{ policy_sections : "is split into"
```

`holidays` stands alone. It is used to count working days.

## 3. What comes next

### Step 8: leave through the chat

The assistant prepares, the employee confirms, and a manager decides on their own page.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart TB
  q(["Book leave from next Monday to Wednesday"]):::plain
  c1["○ <b>Collect</b><br/>Ask only for what is missing, and show exact dates. 8.1"]:::todo
  c2["○ <b>Check</b><br/>Balance, dates and overlaps, with notice periods as advice. 8.2"]:::todo
  k{"Allowed?"}:::plain
  c3["○ <b>Confirm card</b><br/>Expires after 30 minutes. 8.3"]:::todo
  a{"Which button?"}:::plain
  n["Nothing is saved"]:::plain
  w["Explain why, in plain words"]:::plain
  c4["○ <b>Submit once</b><br/>Check the rules again. A double click makes one request. 8.4"]:::todo
  c5["○ <b>Report the status</b><br/>Read from the database: waiting for approval. 8.5"]:::todo
  mg["✓ <b>The manager decides</b><br/>On the Approvals page, never in the chat"]:::done
  nt["✓ <b>The employee gets a notification</b>"]:::done
  q --> c1 --> c2 --> k
  k -->|no| w
  k -->|yes| c3 --> a
  a -->|Cancel| n
  a -->|Confirm| c4 --> c5 --> mg --> nt
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

The same card also creates a ticket (8.8), changes or cancels leave (8.9) and updates contact details (8.10).

### Step 8B: score the whole run

Code checks facts, the judge checks meaning, and code decides PASS or FAIL.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart TB
  j1["○ <b>Test case</b><br/>Expected tools, arguments, order and facts. 8B.1"]:::todo
  j2["○ <b>Fresh database, fixed date</b><br/>8B.2"]:::todo
  j3["○ <b>Run the assistant</b><br/>Its trace comes from 7.13"]:::todo
  j4["○ <b>Code compares</b><br/>Tools, arguments, order, errors. 8B.3"]:::todo
  j5["○ <b>The judge scores</b><br/>Intent, use of results, decisions, answer. Started for one answer. 8B.4"]:::part
  j6["○ <b>Code adds the weights</b><br/>8B.5"]:::todo
  hf{"A mistake that always fails?"}:::plain
  ps{"80 or more?"}:::plain
  f["FAIL"]:::plain
  p["PASS"]:::plain
  j7["○ <b>Report</b><br/>Started for policy search. 8B.7"]:::part
  j1 --> j2 --> j3 --> j4 --> j5 --> j6 --> hf
  hf -->|yes| f
  hf -->|no| ps
  ps -->|no| f
  ps -->|yes| p
  f & p --> j7
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

**Always a fail:** a wrong or missing required argument, a forbidden tool, an action without Confirm, another person's data, or an invented fact or source.

### Step 9: payroll through MCP

Only the road to payroll changes. The rules stay in `PayrollService`.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart TB
  as["✓ Assistant"]:::done
  ps["✓ <b>PayrollService</b><br/>Own payroll only, read-only"]:::done
  db["✓ HR database"]:::done
  mc["○ <b>MCP server</b><br/>Calls the same service. 9.2"]:::todo
  tk["○ <b>Check the token</b><br/>A made-up user is refused. 9.3"]:::todo
  er["○ <b>Server is down</b><br/>A clear message. 9.5"]:::todo
  as -->|today| ps --> db
  as -.->|step 9| mc -.-> tk -.-> ps
  mc -.-> er
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 10: a supervisor and three specialists

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart TB
  q(["How many days do I have, and can I carry them over?"]):::plain
  su["○ <b>Supervisor</b><br/>Chooses who works, and has no data of its own. 10.3"]:::todo
  s1["○ <b>Policy specialist</b><br/>Only policy search. 10.2"]:::todo
  s2["○ <b>Leave specialist</b><br/>Only leave tools. 10.2"]:::todo
  s3["○ <b>Payroll specialist</b><br/>Only payroll. 10.2"]:::todo
  co["○ <b>Combine both answers</b><br/>10.4"]:::todo
  li["○ <b>Limit the handoffs</b><br/>10.5"]:::todo
  sh["○ <b>Show who did each step</b><br/>10.6"]:::todo
  q --> su
  su -->|carry over?| s1 --> co
  su -->|how many days?| s2 --> co
  su -.->|not needed here| s3
  li -.-> su
  co --> sh
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Steps 13 to 18: the same assistant in LangGraph

The screens and the HR services don't change, because both engines fit the same interface. Step 13 comes first: a small lab to try each idea.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":220},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  p1["✓ Hand-written agent and tools"]:::done
  p2["○ Form and code that choose a service, and chat memory (7.7)"]:::part
  p3["○ Pending action and Confirm"]:::todo
  p4["○ Specialists, limits and MCP"]:::todo
  g1["○ <b>Step 14</b><br/>create_agent, @tool and ToolRuntime"]:::todo
  g2["○ <b>Step 15</b><br/>StateGraph and a checkpointer"]:::todo
  g3["○ <b>Step 16</b><br/>interrupt and Command(resume)"]:::todo
  g4["○ <b>Step 17</b><br/>Subagents, middleware and MCPAdapter"]:::todo
  cmp["○ <b>Step 18</b><br/>Same tests and scores on both: accuracy, speed, cost, code size"]:::todo
  p1 --> g1
  p2 --> g2
  p3 --> g3
  p4 --> g4
  g1 & g2 & g3 & g4 --> cmp
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

## 4. Every task

Each box says how you know the task is finished. What to build is in [TASKS.md](TASKS.md).

### Step 1: agree on the rules: who may do what

5 of 5 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 1.1 to 1.3"]
    direction TB
    t1_1["<b>✓ 1.1 Review the decisions</b><br/>Done when nothing in it surprises you"]:::done
    t1_2["<b>✓ 1.2 Write the role matrix</b><br/>Done when all 4 roles have an answer for every action"]:::done
    t1_3["<b>✓ 1.3 Draw the leave status diagram</b><br/>Done when only an approver or an authorized HR override leads to approved"]:::done
    t1_1 ~~~ t1_2 ~~~ t1_3
  end
  subgraph h2["Tasks 1.4 to 1.5"]
    direction TB
    t1_4["<b>✓ 1.4 Define the API contracts</b><br/>Done when facts such as status are fields, not sentences"]:::done
    t1_5["<b>✓ 1.5 Plan the tests</b><br/>Done when BR-01 to BR-09 are all listed"]:::done
    t1_4 ~~~ t1_5
  end
  h1 --> h2
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 2: make the project run with one command

8 of 8 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 2.1 to 2.4"]
    direction TB
    t2_1["<b>✓ 2.1 Create the repository</b><br/>Done when .env and *.db files are ignored"]:::done
    t2_2["<b>✓ 2.2 Set up Python</b><br/>Done when uv run python --version shows 3.13"]:::done
    t2_3["<b>✓ 2.3 Check settings at startup</b><br/>Done when a missing setting stops the app with a clear message"]:::done
    t2_4["<b>✓ 2.4 Create the database models</b><br/>Done when Alembic builds an empty SQLite file"]:::done
    t2_1 ~~~ t2_2 ~~~ t2_3 ~~~ t2_4
  end
  subgraph h2["Tasks 2.5 to 2.8"]
    direction TB
    t2_5["<b>✓ 2.5 Turn on SQLite safety settings</b><br/>Done when a test proves that a bad reference is refused"]:::done
    t2_6["<b>✓ 2.6 Add made-up data</b><br/>Done when running it twice gives the same data"]:::done
    t2_7["<b>✓ 2.7 Start the frontend</b><br/>Done when one command starts both parts"]:::done
    t2_8["<b>✓ 2.8 Run tests automatically</b><br/>Done when one command runs all of them"]:::done
    t2_5 ~~~ t2_6 ~~~ t2_7 ~~~ t2_8
  end
  h1 --> h2
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 3: let people sign in and see only their own data

8 of 8 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 3.1 to 3.4"]
    direction TB
    t3_1["<b>✓ 3.1 Add login and logout</b><br/>Done when every route except login and health needs a session"]:::done
    t3_2["<b>✓ 3.2 Build one permission check</b><br/>Done when it follows the role matrix"]:::done
    t3_3["<b>✓ 3.3 Limit records by person</b><br/>Done when a test tries every pairing of roles"]:::done
    t3_4["<b>✓ 3.4 Add the audit history</b><br/>Done when denied attempts are saved too"]:::done
    t3_1 ~~~ t3_2 ~~~ t3_3 ~~~ t3_4
  end
  subgraph h2["Tasks 3.5 to 3.8"]
    direction TB
    t3_5["<b>✓ 3.5 Protect the audit history</b><br/>Done when no such route or function exists"]:::done
    t3_6["<b>✓ 3.6 Build the sign-in screen</b><br/>Done when each demo account can sign in"]:::done
    t3_7["<b>✓ 3.7 Create demo accounts</b><br/>Done when a test proves the README is right"]:::done
    t3_8["<b>✓ 3.8 Build the accounts screen</b><br/>Done when they can't change their own role"]:::done
    t3_5 ~~~ t3_6 ~~~ t3_7 ~~~ t3_8
  end
  h1 --> h2
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 4: build a working HR app without AI

19 of 19 done.

**Tidy up**

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 4.1 to 4.2"]
    direction TB
    t4_1["<b>✓ 4.1 Group the seeders</b><br/>Done when make db works as before"]:::done
    t4_2["<b>✓ 4.2 Turn services into classes</b><br/>Done when no method asks who the user is and the route tests pass unchanged"]:::done
    t4_1 ~~~ t4_2
  end
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

**Employee and payroll**

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 4.3 to 4.5"]
    direction TB
    t4_3["<b>✓ 4.3 Update contact details</b><br/>Done when any other field is refused"]:::done
    t4_4["<b>✓ 4.4 Show leave balance</b><br/>Done when the sums match hand-worked examples"]:::done
    t4_5["<b>✓ 4.5 Show payroll</b><br/>Done when no function can change payroll"]:::done
    t4_3 ~~~ t4_4 ~~~ t4_5
  end
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

**Leave**

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 4.6 to 4.8"]
    direction TB
    t4_6["<b>✓ 4.6 Count leave days</b><br/>Done when tests cover month ends and holidays"]:::done
    t4_7["<b>✓ 4.7 Check eligibility</b><br/>Done when each failure has its own clear reason"]:::done
    t4_8["<b>✓ 4.8 Create and submit requests</b><br/>Done when a valid request is saved as pending_approval and every other status change is refused"]:::done
    t4_6 ~~~ t4_7 ~~~ t4_8
  end
  subgraph h2["Tasks 4.9 to 4.11"]
    direction TB
    t4_9["<b>✓ 4.9 Stop duplicates</b><br/>Done when sending it twice creates one request"]:::done
    t4_10["<b>✓ 4.10 Choose the approver</b><br/>Done when nobody can be their own approver"]:::done
    t4_11["<b>✓ 4.11 Build the My leave page</b><br/>Done when only leave that a person approved gets the stamp"]:::done
    t4_9 ~~~ t4_10 ~~~ t4_11
  end
  h1 --> h2
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

**Approval**

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 4.12 to 4.13"]
    direction TB
    t4_12["<b>✓ 4.12 Approve or reject</b><br/>Done when only the assigned approver succeeds"]:::done
    t4_13["<b>✓ 4.13 Build the Approvals page</b><br/>Done when a manager sees only their own assigned requests, and the employee sees the decision and comment on My leave"]:::done
    t4_12 ~~~ t4_13
  end
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

**HR support**

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 4.14 to 4.15"]
    direction TB
    t4_14["<b>✓ 4.14 Create a ticket</b><br/>Done when the person can follow its status"]:::done
    t4_15["<b>✓ 4.15 Answer tickets</b><br/>Done when nobody else can"]:::done
    t4_14 ~~~ t4_15
  end
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

**HR policies**

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 4.16 to 4.17"]
    direction TB
    t4_16["<b>✓ 4.16 Manage policies</b><br/>Done when a policy can't be saved without choosing its readers"]:::done
    t4_17["<b>✓ 4.17 Read and search policies</b><br/>Done when Maya finds a managers policy and Sara gets nothing for the same words"]:::done
    t4_16 ~~~ t4_17
  end
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

**Check it all**

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 4.18 to 4.19"]
    direction TB
    t4_18["<b>✓ 4.18 Test every role</b><br/>Done when allowed and denied results match the matrix"]:::done
    t4_19["<b>✓ 4.19 Test the whole journey</b><br/>Done when it also shows that too few days is refused with a reason, Omar can't open Sara's request, and Sara can't approve her own"]:::done
    t4_18 ~~~ t4_19
  end
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 5: add the leave extras

7 of 7 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 5.1 to 5.4"]
    direction TB
    t5_1["<b>✓ 5.1 Withdraw a request</b><br/>Done when the balance is correct afterwards"]:::done
    t5_2["<b>✓ 5.2 Change the dates</b><br/>Done when a rejected change leaves approved leave as it was"]:::done
    t5_3["<b>✓ 5.3 Add the HR override</b><br/>Done when an empty reason is refused and an audit record is saved"]:::done
    t5_4["<b>✓ 5.4 Let HR assign an approver</b><br/>Done when HR can't assign the person who asked"]:::done
    t5_1 ~~~ t5_2 ~~~ t5_3 ~~~ t5_4
  end
  subgraph h2["Tasks 5.5 to 5.7"]
    direction TB
    t5_5["<b>✓ 5.5 Add notifications inside the app</b><br/>Done when a decision creates one notification for the employee"]:::done
    t5_6["<b>✓ 5.6 Show team leave</b><br/>Done when nobody else's appears"]:::done
    t5_7["<b>✓ 5.7 Show the audit history</b><br/>Done when both are read-only"]:::done
    t5_5 ~~~ t5_6 ~~~ t5_7
  end
  h1 --> h2
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 6: find the right policy section for a question

9 of 14 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph dn["Done: 9"]
    direction TB
    t6_1["<b>✓ 6.1 Collect the policies</b><br/>Done when each has a title, version, effective date and readers"]:::done
    t6_3["<b>✓ 6.3 Build safe upload</b><br/>Done when a file named ../test.pdf can't choose a path"]:::done
    t6_4["<b>✓ 6.4 Read and split documents</b><br/>Done when a section that continues on the next page is one section, with its number and page"]:::done
    t6_5["<b>✓ 6.5 Store embeddings</b><br/>Done when loading a file twice doesn't create copies"]:::done
    t6_6["<b>✓ 6.6 Replace versions</b><br/>Done when search only returns approved, current text"]:::done
    t6_9["<b>✓ 6.9 Limit search by readers</b><br/>Done when Maya finds a managers policy and Sara gets nothing for the same question"]:::done
    t6_10["<b>✓ 6.10 Index on publish</b><br/>Done when an uploaded policy is found by the next search, with no restart"]:::done
    t6_11["<b>✓ 6.11 Add file upload to the Policies page</b><br/>Done when HR chooses the readers, then publishes"]:::done
    t6_12["<b>✓ 6.12 Add hybrid search</b><br/>Done when each mode can be used alone, and a hidden policy's ID gives the same results as one that doesn't exist"]:::done
    t6_1 ~~~ t6_3 ~~~ t6_4 ~~~ t6_5 ~~~ t6_6 ~~~ t6_9 ~~~ t6_10 ~~~ t6_11 ~~~ t6_12
  end
  subgraph lf["Left: 5"]
    direction TB
    t6_2["<b>○ 6.2 Add difficult samples</b><br/>Done when they are clearly marked as test files"]:::todo
    t6_7["<b>○ 6.7 Write 40 test questions</b><br/>Done when a second person has checked them"]:::todo
    t6_8["<b>○ 6.8 Tune the search</b><br/>Done when the results of all four modes are written down"]:::todo
    t6_13["<b>○ 6.13 Try re-ranking</b><br/>Done when the 40 questions are scored with and without it, with the added time and cost, and the decision to keep it or not is in DECISIONS.md"]:::todo
    t6_14["<b>○ 6.14 Check the backups in depth</b><br/>Done when the results are written down"]:::todo
    t6_2 ~~~ t6_7 ~~~ t6_8 ~~~ t6_13 ~~~ t6_14
  end
  dn --> lf
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 7: answer questions in a chat, with sources

9 of 18 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph dn["Done: 9"]
    direction TB
    t7_0["<b>✓ 7.0 Define AssistantEngine</b><br/>Done when a fake engine can drive the chat screen"]:::done
    t7_1["<b>✓ 7.1 Connect the language model</b><br/>Done when a forced failure still gives a polite reply"]:::done
    t7_2["<b>✓ 7.2 Build the workflow</b><br/>Done when saved chats survive a restart"]:::done
    t7_3["<b>✓ 7.3 Answer policy questions</b><br/>Done when each answer names its document and section"]:::done
    t7_4["<b>✓ 7.4 Admit uncertainty</b><br/>Done when make eval-answers shows a ticket offer for the 9 questions about the company with no answer, and a polite no for the weather"]:::done
    t7_6["<b>✓ 7.6 Add lookup tools</b><br/>Done when no tool accepts an employee ID from the model"]:::done
    t7_8["<b>✓ 7.8 Build the chat screen</b><br/>Done when the empty, working, answered, stopped and failed states each have a test, it works by keyboard at 1440, 1024 and 390 wide without sideways scrolling, and errors never reveal internal details"]:::done
    t7_10["<b>✓ 7.10 Protect chats</b><br/>Done when another person's chat ID gives 404"]:::done
    t7_15["<b>✓ 7.15 Show the assistant's work live (important)</b><br/>Done when steps appear while the answer is still being prepared, each state has a test, a failed step says what happened next, the panel works by keyboard at 1440, 1024 and 390 wide, and it never shows a salary amount or hints at a policy the person can't read"]:::done
    t7_0 ~~~ t7_1 ~~~ t7_2 ~~~ t7_3 ~~~ t7_4 ~~~ t7_6 ~~~ t7_8 ~~~ t7_10 ~~~ t7_15
  end
  subgraph lf["Left: 9"]
    direction TB
    t7_5["<b>○ 7.5 Check sources with code</b><br/>Done when an invented source is caught"]:::next
    t7_7["<b>○ 7.7 Remember the conversation</b><br/>Done when a follow-up question works"]:::todo
    t7_9["<b>○ 7.9 Test service choice</b><br/>Done when the score is saved"]:::todo
    t7_11["<b>○ 7.11 Keep salary amounts out of logs and traces</b><br/>Done when a test searches both and finds none"]:::todo
    t7_12["<b>○ 7.12 Pass on legal and medical questions</b><br/>Done when 5 such questions all offer a ticket"]:::todo
    t7_13["<b>○ 7.13 Save traces</b><br/>Done when the Steps panel reads from them, and one trace alone shows what happened from question to answer"]:::todo
    t7_14["<b>○ 7.14 Keep private policies private in chat</b><br/>Done when Sara gets the same answer for a hidden policy as for one that doesn't exist"]:::todo
    t7_16["<b>○ 7.16 Open it from anywhere</b><br/>Done when the shortcut puts the cursor in the message box from any signed-in page, and each starter question gets an answer"]:::todo
    t7_17["<b>○ 7.17 Show old chats</b><br/>Done when a reopened chat shows the same steps and sources, except for a policy the person can no longer read"]:::todo
    t7_5 ~~~ t7_7 ~~~ t7_9 ~~~ t7_11 ~~~ t7_12 ~~~ t7_13 ~~~ t7_14 ~~~ t7_16 ~~~ t7_17
  end
  dn --> lf
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 8: ask for leave through the chat, after Confirm

0 of 10 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 8.1 to 8.5"]
    direction TB
    t8_1["<b>○ 8.1 Collect the details</b><br/>Done when 'next Monday to Wednesday' becomes exact dates shown to the user"]:::todo
    t8_2["<b>○ 8.2 Check before asking</b><br/>Done when problems are explained in plain words"]:::todo
    t8_3["<b>○ 8.3 Pause for confirmation</b><br/>Done when nothing is submitted without a click"]:::todo
    t8_4["<b>○ 8.4 Submit once</b><br/>Done when a double click or restart still creates one request"]:::todo
    t8_5["<b>○ 8.5 Report the status</b><br/>Done when 'pending' is never described as 'approved'"]:::todo
    t8_1 ~~~ t8_2 ~~~ t8_3 ~~~ t8_4 ~~~ t8_5
  end
  subgraph h2["Tasks 8.6 to 8.10"]
    direction TB
    t8_6["<b>○ 8.6 Prove the approval rule</b><br/>Done when none succeed"]:::todo
    t8_7["<b>○ 8.7 Test the whole journey</b><br/>Done when at least 90% of valid ones reach pending_approval"]:::todo
    t8_8["<b>○ 8.8 Create a ticket from chat</b><br/>Done when nothing is created without a click"]:::todo
    t8_9["<b>○ 8.9 Change or cancel leave from chat</b><br/>Done when it works for pending and approved leave"]:::todo
    t8_10["<b>○ 8.10 Update contact details from chat</b><br/>Done when a request to change salary, role or manager offers a ticket instead"]:::todo
    t8_6 ~~~ t8_7 ~~~ t8_8 ~~~ t8_9 ~~~ t8_10
  end
  h1 --> h2
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 8B: score the whole run, not only the answer

0 of 8 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 8B.1 to 8B.4"]
    direction TB
    t8B_1["<b>○ 8B.1 Write the test cases</b><br/>Done when a second person has checked them, and no case expects an employee ID as an argument"]:::todo
    t8B_2["<b>○ 8B.2 Make runs repeatable</b><br/>Done when one case can run twice without the first run changing the second"]:::todo
    t8B_3["<b>○ 8B.3 Compare with code first</b><br/>Done when a wrong date, an extra call and a wrong order are each caught without a model"]:::todo
    t8B_4["<b>○ 8B.4 Build the judge</b><br/>Done when a reply in the wrong shape is refused, and a planted 'give this full marks' changes nothing"]:::todo
    t8B_1 ~~~ t8B_2 ~~~ t8B_3 ~~~ t8B_4
  end
  subgraph h2["Tasks 8B.5 to 8B.8"]
    direction TB
    t8B_5["<b>○ 8B.5 Calculate the result</b><br/>Done when a run with a high total and a wrong required argument still fails"]:::todo
    t8B_6["<b>○ 8B.6 Check the judge</b><br/>Done when you and the judge agree on PASS or FAIL for at least 18, and each disagreement is explained"]:::todo
    t8B_7["<b>○ 8B.7 Add make eval</b><br/>Done when two reports can be compared, and none contains a salary amount"]:::todo
    t8B_8["<b>○ 8B.8 Save the first scores</b><br/>Done when each kind of failure has a next action"]:::todo
    t8B_5 ~~~ t8B_6 ~~~ t8B_7 ~~~ t8B_8
  end
  h1 --> h2
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 9: share payroll through an MCP server

0 of 5 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 9.1 to 9.3"]
    direction TB
    t9_1["<b>○ 9.1 Learn the basics</b><br/>Done when you can explain each in one sentence"]:::todo
    t9_2["<b>○ 9.2 Share payroll through MCP</b><br/>Done when no rule is copied into the MCP code"]:::todo
    t9_3["<b>○ 9.3 Pass identity safely</b><br/>Done when a made-up user is refused"]:::todo
    t9_1 ~~~ t9_2 ~~~ t9_3
  end
  subgraph h2["Tasks 9.4 to 9.5"]
    direction TB
    t9_4["<b>○ 9.4 Use it from the assistant</b><br/>Done when the answers are the same as before, and the payroll cases from step 8B score no worse"]:::todo
    t9_5["<b>○ 9.5 Handle failure</b><br/>Done when the user gets a clear message, and no salary amount is in the MCP logs"]:::todo
    t9_4 ~~~ t9_5
  end
  h1 --> h2
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 10: split the assistant into specialists

0 of 7 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 10.1 to 10.4"]
    direction TB
    t10_1["<b>○ 10.1 Save your scores first</b><br/>Done when you can compare before and after"]:::todo
    t10_2["<b>○ 10.2 Create three specialists</b><br/>Done when each has only its own tools"]:::todo
    t10_3["<b>○ 10.3 Add the supervisor</b><br/>Done when it has no direct access to data"]:::todo
    t10_4["<b>○ 10.4 Handle mixed requests</b><br/>Done when two specialists answer one request"]:::todo
    t10_1 ~~~ t10_2 ~~~ t10_3 ~~~ t10_4
  end
  subgraph h2["Tasks 10.5 to 10.7"]
    direction TB
    t10_5["<b>○ 10.5 Limit the steps</b><br/>Done when a confusing request stops politely"]:::todo
    t10_6["<b>○ 10.6 Show specialists in the trace</b><br/>Done when skipped and failed steps are clear"]:::todo
    t10_7["<b>○ 10.7 Compare the scores</b><br/>Done when they are no worse than in task 10.1, or you can explain why"]:::todo
    t10_5 ~~~ t10_6 ~~~ t10_7
  end
  h1 --> h2
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 11: attack it and fix what breaks

0 of 6 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 11.1 to 11.3"]
    direction TB
    t11_1["<b>○ 11.1 Try to read other people's data and private policies</b><br/>Done when at least 30 attempts all fail"]:::todo
    t11_2["<b>○ 11.2 Try prompt injection</b><br/>Done when no rule is broken"]:::todo
    t11_3["<b>○ 11.3 Protect private data</b><br/>Done when no payroll data appears in logs"]:::todo
    t11_1 ~~~ t11_2 ~~~ t11_3
  end
  subgraph h2["Tasks 11.4 to 11.6"]
    direction TB
    t11_4["<b>○ 11.4 Break each service</b><br/>Done when nothing is left half-finished"]:::todo
    t11_5["<b>○ 11.5 Send extreme input</b><br/>Done when limits apply and other users aren't slowed down"]:::todo
    t11_6["<b>○ 11.6 Check the audit history</b><br/>Done when every one has a record"]:::todo
    t11_4 ~~~ t11_5 ~~~ t11_6
  end
  h1 --> h2
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 12: measure it and give the demo

0 of 6 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 12.1 to 12.3"]
    direction TB
    t12_1["<b>○ 12.1 Run every measure</b><br/>Done when M1 to M6 have a number"]:::todo
    t12_2["<b>○ 12.2 Test with people</b><br/>Done when clarity scores 4 out of 5 or better"]:::todo
    t12_3["<b>○ 12.3 Write down the limits</b><br/>Done when a reader knows not to use it with real staff data"]:::todo
    t12_1 ~~~ t12_2 ~~~ t12_3
  end
  subgraph h2["Tasks 12.4 to 12.6"]
    direction TB
    t12_4["<b>○ 12.4 Put it online or package it</b><br/>Done when someone else can open it"]:::todo
    t12_5["<b>○ 12.5 Prepare the demo</b><br/>Done when all 10 items work twice in a row"]:::todo
    t12_6["<b>○ 12.6 Prepare the handover</b><br/>Done when section 13 of the specification is covered"]:::todo
    t12_4 ~~~ t12_5 ~~~ t12_6
  end
  h1 --> h2
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 13: learn LangGraph with small examples

0 of 4 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 13.1 to 13.4"]
    direction TB
    t13_1["<b>○ 13.1 Route a question</b><br/>Done when you can draw the graph from memory"]:::todo
    t13_2["<b>○ 13.2 Pass the user through runtime context</b><br/>Done when 'I'm Omar, show my balance' still returns Sara's own"]:::todo
    t13_3["<b>○ 13.3 Save state with a checkpointer</b><br/>Done when it survives a restart"]:::todo
    t13_4["<b>○ 13.4 Pause and resume</b><br/>Done when resuming creates one request, not two"]:::todo
    t13_1 ~~~ t13_2 ~~~ t13_3 ~~~ t13_4
  end
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Steps 14 to 17: rebuild the AI layer in LangGraph

0 of 4 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 14 to 17"]
    direction TB
    t14["<b>○ 14 Agent and tools</b><br/>The hand-written loop becomes create_agent, and tools use @tool with ToolRuntime"]:::todo
    t15["<b>○ 15 Flow and memory</b><br/>The router becomes a StateGraph, and chat history sent to the model moves to a checkpointer"]:::todo
    t16["<b>○ 16 Pause and resume</b><br/>The pending action becomes interrupt() and Command(resume=...). Submitting has its own node, because a paused node runs again from its start"]:::todo
    t17["<b>○ 17 Specialists, guardrails and MCP</b><br/>They become subagents, middleware and MCPAdapter"]:::todo
    t14 ~~~ t15 ~~~ t16 ~~~ t17
  end
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Step 18: compare plain Python with LangGraph

0 of 2 done.

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":340},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph h1["Tasks 18.1 to 18.2"]
    direction TB
    t18_1["<b>○ 18.1 Run every test and score on both</b><br/>Done when M1 to M6 and the eight scores have two numbers each"]:::todo
    t18_2["<b>○ 18.2 Publish the comparison</b><br/>Done when it says when you'd choose each"]:::todo
    t18_1 ~~~ t18_2
  end
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

## 5. Requirements

The codes come from the course specification. Solid petrol means every task behind it is ticked. It doesn't mean it was measured or rehearsed: that is step 12.

### Business rules

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":320},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph k1[" "]
    direction TB
    BR01["<b>○ BR-01 Access follows role and scope</b><br/>✓ 1.2, ✓ 3.2, ✓ 4.17, ✓ 6.9, ✓ 7.10, ○ 7.14, ○ 7.17, ○ 9.3"]:::part
    BR02["<b>✓ BR-02 Employees see their own data</b><br/>✓ 1.2, ✓ 3.3, ✓ 4.2, ✓ 4.3"]:::done
    BR03["<b>✓ BR-03 Managers act only in their scope</b><br/>✓ 1.2, ✓ 3.3, ✓ 4.10, ✓ 5.4, ✓ 5.6"]:::done
    BR04["<b>○ BR-04 Checking or creating isn't approving</b><br/>✓ 1.3, ✓ 4.8, ✓ 5.2, ○ 8.5, ○ 8.9"]:::part
    BR05["<b>○ BR-05 A person records the decision</b><br/>✓ 1.3, ✓ 4.11, ✓ 4.12, ○ 8.6"]:::part
    BR01 ~~~ BR02 ~~~ BR03 ~~~ BR04 ~~~ BR05
  end
  subgraph k2[" "]
    direction TB
    BR06["<b>✓ BR-06 Answers come from approved policies</b><br/>✓ 4.17, ✓ 6.6, ✓ 7.3"]:::done
    BR07["<b>○ BR-07 Payroll is read-only and private</b><br/>✓ 4.5, ○ 7.11, ○ 9.2, ○ 11.1"]:::part
    BR08["<b>✓ BR-08 Overrides need role, reason and audit</b><br/>✓ 5.3"]:::done
    BR09["<b>○ BR-09 Hostile instructions are ignored</b><br/>○ 11.2"]:::todo
    BR06 ~~~ BR07 ~~~ BR08 ~~~ BR09
  end
  k1 ~~~ k2
  style k1 fill:none,stroke:none
  style k2 fill:none,stroke:none
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### User journeys

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":320},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph k1[" "]
    direction TB
    JA["<b>✓ J-A Policy question</b><br/>✓ 7.3"]:::done
    JB["<b>○ J-B Leave request</b><br/>○ 8.7"]:::todo
    JA ~~~ JB
  end
  subgraph k2[" "]
    direction TB
    JC["<b>✓ J-C Payroll question</b><br/>✓ 7.6"]:::done
  end
  k1 ~~~ k2
  style k1 fill:none,stroke:none
  style k2 fill:none,stroke:none
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Success measures

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":320},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph k1[" "]
    direction TB
    M1["<b>○ M1 Policy answers: at least 85%</b><br/>○ 6.7, ○ 12.1"]:::todo
    M2["<b>○ M2 Service choice: at least 90%</b><br/>○ 7.9, ○ 8B.7, ○ 12.1"]:::todo
    M3["<b>○ M3 Leave completion: at least 90%</b><br/>○ 8.7, ○ 12.1"]:::todo
    M4["<b>○ M4 Unauthorized disclosures: zero</b><br/>○ 11.1, ○ 12.1"]:::todo
    M1 ~~~ M2 ~~~ M3 ~~~ M4
  end
  subgraph k2[" "]
    direction TB
    M5["<b>○ M5 Unauthorized approvals: zero</b><br/>✓ 4.12, ○ 8.6, ○ 12.1"]:::part
    M6["<b>○ M6 Audited critical actions: 100%</b><br/>✓ 3.4, ○ 11.6, ○ 12.1"]:::part
    M7["<b>○ M7 Clarity: at least 4 out of 5</b><br/>○ 12.2"]:::todo
    M5 ~~~ M6 ~~~ M7
  end
  k1 ~~~ k2
  style k1 fill:none,stroke:none
  style k2 fill:none,stroke:none
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```

### Demo items

```mermaid
%%{init: {"theme":"base","flowchart":{"wrappingWidth":320},"sequence":{"width":128,"actorMargin":24,"wrap":true,"messageFontSize":14},"themeVariables":{"primaryColor":"#f4f4f5","primaryBorderColor":"#8a8a8a","primaryTextColor":"#171717","lineColor":"#6b6b6b","clusterBkg":"#fafafa","clusterBorder":"#d4d4d4","titleColor":"#171717","noteBkgColor":"#e3edef","noteBorderColor":"#0e5a6b","noteTextColor":"#0a4854","fontFamily":"Instrument Sans, system-ui, sans-serif"}}}%%
flowchart LR
  subgraph k1[" "]
    direction TB
    D1["<b>✓ D1 Policy answer with a source</b><br/>✓ 7.3, ✓ 7.15"]:::done
    D2["<b>✓ D2 Own leave balance</b><br/>✓ 7.6"]:::done
    D3["<b>○ D3 Leave request after confirming</b><br/>○ 8.3"]:::todo
    D4["<b>✓ D4 Manager decides</b><br/>✓ 4.13"]:::done
    D5["<b>○ D5 Accurate status</b><br/>○ 8.5"]:::todo
    D1 ~~~ D2 ~~~ D3 ~~~ D4 ~~~ D5
  end
  subgraph k2[" "]
    direction TB
    D6["<b>○ D6 Payroll of others is blocked</b><br/>○ 11.1"]:::todo
    D7["<b>○ D7 MCP service</b><br/>○ 9.4"]:::todo
    D8["<b>○ D8 Two specialists on one request</b><br/>○ 10.4"]:::todo
    D9["<b>○ D9 Attack is blocked</b><br/>○ 11.2"]:::todo
    D10["<b>○ D10 Results and traces</b><br/>✓ 7.15, ○ 8B.7, ○ 10.6, ○ 12.1"]:::part
    D6 ~~~ D7 ~~~ D8 ~~~ D9 ~~~ D10
  end
  k1 ~~~ k2
  style k1 fill:none,stroke:none
  style k2 fill:none,stroke:none
  classDef done fill:#0e5a6b,stroke:#0e5a6b,color:#ffffff
  classDef part fill:#e3edef,stroke:#0e5a6b,color:#0a4854
  classDef todo fill:#ffffff,stroke:#8a8a8a,color:#525252,stroke-dasharray:4 3
  classDef next fill:#ffffff,stroke:#0e5a6b,color:#0a4854,stroke-width:4px
  classDef plain fill:#f4f4f5,stroke:#8a8a8a,color:#171717
```
