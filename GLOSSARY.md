# HR Assistant

One assistant that helps people with HR questions, their own records and leave requests, while people keep every decision.

## People

**Employee**:
Anyone with an HR record. Every signed-in person is one, whatever their **Role**.
_Avoid_: User, staff member

**Account**:
The email, password and **Role** that let an **Employee** sign in.
_Avoid_: User, login

**Role**:
What an **Account** may do beyond its own records: employee, manager, HR administrator or system administrator.
_Avoid_: Permission level, group

**Direct report**:
An **Employee** whose reporting manager is the person in question.
_Avoid_: Subordinate, team member

**Approver**:
The one person named on a **Leave request** to decide it. Usually the reporting manager, but not always.
_Avoid_: Reviewer, manager (when you mean this)

## Leave

**Leave request**:
An **Employee**'s request for time off, from draft to outcome.
_Avoid_: Application, ticket, booking

**Leave balance**:
The days an **Employee** can still request for one leave type in one year.
_Avoid_: Quota, credit

**Reserved days**:
Days held by a **Leave request** that has been submitted and has no outcome yet.
_Avoid_: Pending days, blocked days

**Carried days**:
Unused annual days brought in from last year. They expire.
_Avoid_: Rollover

**Decision**:
The approval or rejection recorded by the **Approver**.
_Avoid_: Response, result

**Override**:
A **Decision** made by an HR administrator in place of the **Approver**, always with a reason.
_Avoid_: Force approve, escalation

**Change of dates**:
A new **Leave request** that names the one it replaces.
_Avoid_: Edit, reschedule

**Notification**:
A short note inside the app that something happened to a **Leave request**.
_Avoid_: Message (that belongs to a chat), alert, email

## Knowledge and support

**Policy**:
An HR document with a version and an effective date. Only a published one may be quoted.
_Avoid_: Document, file, knowledge base article

**Policy ID**:
The code printed in a **Policy**, such as HR-LEAVE-001. Every version keeps it, and a policy can be without one.
_Avoid_: Policy number, reference

**Readers**:
Who may read a **Policy**: everyone, managers, or HR.
_Avoid_: Audience, visibility, access level

**Ingestion**:
Reading a **Policy** file, splitting it into sections and making it searchable.
_Avoid_: Import, indexing, training

**Section**:
One part of a **Policy** under its own heading. The piece that search finds.
_Avoid_: Passage, page

**Chunk**:
The part of a **Section** that gets one **Embedding**. Most sections are one chunk.
_Avoid_: Fragment, passage

**Embedding**:
The meaning of a **Chunk** or a question as a list of numbers, so that two can be compared.
_Avoid_: Vector (outside the code that compares them), fingerprint

**Judge**:
The second model that scores an answer in `make eval`. It never decides PASS or FAIL.
_Avoid_: Evaluator, grader

**Source**:
The **Policy** section that supports an answer.
_Avoid_: Citation, reference

**Ticket**:
A question or problem handed to HR staff, with a reference number.
_Avoid_: Case, issue, request

## Assistant

**Engine**:
The replaceable part that turns a message into an answer. There are two: plain Python and LangGraph.
_Avoid_: Bot, agent (when you mean the whole part)

**Specialist**:
An agent inside an **Engine** that handles one topic and has only that topic's tools.
_Avoid_: Sub-bot, worker

**Step**:
One thing the assistant did for an answer, such as searching the policies, shown with its result and time.
_Avoid_: Trace line, event, thought

**Pending action**:
Something the assistant prepared that waits for the person to press Confirm.
_Avoid_: Draft (that is a **Leave request** status), approval

**Confirm**:
The **Employee**'s agreement to submit their own **Pending action**. It is never a **Decision**.
_Avoid_: Approve
