# API contracts

What the frontend sends and what the backend answers. [RULES.md](RULES.md) says who may call each route.

Built so far: health, sign-in, accounts, employee information, support tickets, policies, leave requests, notifications, the audit history, and chats without Confirm cards (7.2). Each section names the step that builds it.

## Rules for every route

- Every route starts with `/api` and uses JSON, except files and chat streaming.
- Every route needs a signed-in session, except `/api/health` and `/api/auth/sign-in`.
- The session is an HttpOnly cookie. There is no user ID in any request about "me".
- Routes that change data also check that the request came from our own site.
- **Facts are fields.** The screen reads `status: "approved"`. It never searches a sentence for the word "approved".
- Dates are `YYYY-MM-DD`. Times are UTC, such as `2026-12-30T14:05:00Z`. Money is whole cents. IDs are UUIDs.
- Lists return `{"items": [...], "next_cursor": null}`.

### Errors

Every error has the same shape:

```json
{
  "error": {
    "code": "insufficient_balance",
    "message": "You have 2 annual days left and this request needs 3.",
    "fields": { "end_date": "Choose an earlier date." }
  }
}
```

`code` is for the program, `message` is for the person, and `fields` appears only for form errors. Internal details stay in the server log.

| HTTP | `code` | When |
|---|---|---|
| 401 | `not_signed_in`, `wrong_credentials` | No session, or a failed sign-in |
| 403 | `forbidden` | The role may never do this |
| 403 | `password_change_required` | A temporary password must be changed first |
| 403 | `wrong_origin` | The request came from another website |
| 404 | `not_found` | It doesn't exist, or it isn't yours to see |
| 409 | `invalid_status_change`, `leave_started`, `already_answered` | The record has moved on |
| 409 | `email_taken`, `account_exists` | Another account already uses it |
| 409 | `policy_exists` | This policy already has that version |
| 422 | `invalid_input`, `reason_required` | A field is missing or wrong |
| 422 | `insufficient_balance`, `overlapping_request`, `date_in_past`, `crosses_year_end`, `no_working_days`, `cannot_change` | A leave rule failed |
| 429 | `too_many_attempts` | Too many requests or sign-in attempts |
| 500 | `internal_error` | A bug. Details are only in the server log |
| 503 | `search_unavailable` | Policy search can't reach its model or the vector database |
| 503 | `assistant_unavailable` | The model or a service is down |

## Sign-in (step 3)

| Route | Sends | Returns |
|---|---|---|
| `POST /api/auth/sign-in` | `email`, `password` | The user, and sets the cookie |
| `POST /api/auth/sign-out` | Nothing | `204` |
| `GET /api/auth/me` | Nothing | The user |
| `POST /api/auth/change-password` | `current_password`, `new_password` | `204` |

```json
{
  "id": "0b6f...",
  "name": "Sara Khan",
  "email": "sara@example.com",
  "role": "employee",
  "must_change_password": false,
  "permissions": ["profile.read", "leave_request.create"]
}
```

`permissions` lists every action the role may do, so the screens know which menu items to show. The server still checks each request.

`role` is `employee`, `manager`, `hr_admin` or `system_admin`. There is no registration route. A wrong email and a wrong password give the same answer, so nobody can test which emails exist. After 5 wrong passwords, that email has to wait 15 minutes.

A session lasts 12 hours. Changing a password needs at least 12 characters and signs out every other session.

## Accounts (step 3)

| Route | Sends | Returns |
|---|---|---|
| `GET /api/accounts` | Nothing | List of accounts |
| `GET /api/accounts/candidates` | Nothing | Employees without an account |
| `POST /api/accounts` | `employee_id`, `email`, `role` | Account and a one-time `temporary_password` |
| `PATCH /api/accounts/{id}` | `role` or `active` | Account |
| `POST /api/accounts/{id}/reset-password` | Nothing | A one-time `temporary_password` |

```json
{
  "id": "c31d...",
  "employee_id": "0b6f...",
  "name": "Sara Khan",
  "job_title": "Software Engineer",
  "email": "sara@example.com",
  "role": "employee",
  "active": true,
  "must_change_password": false,
  "can_change": true
}
```

`can_change` is false for your own account. A temporary password is shown once and must be changed at the next sign-in.

## Employee information (step 4, profiles in step 3)

| Route | Returns |
|---|---|
| `GET /api/me/profile` | `name`, `department`, `job_title`, `manager_name`, `phone`, `address` |
| `PATCH /api/me/contact` | Sends `phone` or `address`. Returns the profile |
| `GET /api/me/leave-balance?year=2027` | Balance for each leave type |
| `GET /api/me/payroll?period=2026-12` | One summary. Without `period`, the latest |
| `GET /api/employees/{id}/profile` | Same as `/me/profile`. `phone` and `address` are `null` when the reader may not see them |
| `GET /api/employees/{id}/leave-balance?year=2027` | Same as `/me/leave-balance` |

`PATCH /api/me/contact` refuses any other field. The audit history saves which fields changed, never the new values.

There is no route for another person's payroll, and no route that changes payroll.

```json
{
  "year": 2027,
  "balances": [
    {
      "leave_type": "annual",
      "allowance_days": 20,
      "carried_days": 3,
      "carried_expire_on": "2027-03-31",
      "used_days": 4,
      "reserved_days": 2,
      "remaining_days": 17
    }
  ],
  "holidays": [{ "day": "2027-03-26", "name": "Good Friday" }]
}
```

`remaining_days` = `allowance_days` + `carried_days` - `used_days` - `reserved_days`. Without `year`, it is the current one in Toronto. Carried days are used first. After `carried_expire_on`, `carried_days` shrinks to the ones used in time, so the sum above stays true. `carried_expire_on` is `null` when nothing was carried. Unpaid leave has no balance, so it isn't listed. `holidays` are the year's public holidays, for the year planner.

```json
{
  "period": "2026-12",
  "gross_cents": 620000,
  "deductions_cents": 148000,
  "net_cents": 472000,
  "currency": "CAD",
  "pay_date": "2026-12-31",
  "bank_account_last4": "4821"
}
```

## Support tickets (step 4)

| Route | Sends | Returns |
|---|---|---|
| `POST /api/tickets` | `category`, `summary` | Ticket |
| `GET /api/tickets` | Nothing | Own tickets, or all for HR |
| `GET /api/tickets/{id}` | Nothing | Ticket |
| `PATCH /api/tickets/{id}` | `status`, `reply` | Ticket |

```json
{
  "id": "5d1e...",
  "reference": "HR-2026-0042",
  "requester": { "id": "0b6f...", "name": "Sara Khan" },
  "category": "payroll",
  "summary": "My December summary is missing.",
  "status": "open",
  "reply": null,
  "created_at": "2026-12-30T14:05:00Z"
}
```

`category` is `policy`, `leave`, `payroll` or `other`. `status` is `open`, `in_progress` or `resolved`. Numbers start again each year. The list is newest first. The audit history saves which fields changed, never what people wrote.

## Leave requests (steps 4 and 5)

| Route | Sends | Returns |
|---|---|---|
| `POST /api/leave-requests/check` | `leave_type`, `start_date`, `end_date`, optional `replaces_id` | Working days and problems. Saves nothing |
| `POST /api/leave-requests` | Same, plus optional `note` | Request with status `draft` |
| `GET /api/leave-requests?scope=own` | `scope`: `own`, `team`, `assigned` or `all` | List |
| `GET /api/leave-requests/{id}` | Nothing | Request |
| `POST /api/leave-requests/{id}/submit` | `Idempotency-Key` header | Request |
| `POST /api/leave-requests/{id}/withdraw` | Nothing | Request |
| `POST /api/leave-requests/{id}/decision` | `decision`, optional `comment` | Request |
| `GET /api/leave-requests/{id}/approvers` | Nothing | The people HR can choose from |
| `POST /api/leave-requests/{id}/approver` | `approver_id` | Request |
| `POST /api/leave-requests/{id}/override` | `decision`, `reason` | Request |

`replaces_id` names the request whose dates are being changed. [RULES.md](RULES.md#changing-the-dates) says what happens to the old one.

`leave_type` is `annual`, `sick` or `unpaid`. `decision` is `approved` or `rejected`.

**Sending the same `Idempotency-Key` twice returns the first result.** A double click or a retry can't create a second submission, even from a second draft. Sending an already sent request with another key gives `409 invalid_status_change`.

Creating and submitting both check the leave rules. When one fails, the error's `code` is the first problem and its `message` lists all of them. `scope=own` shows only requests that were sent, latest leave first, so no drafts. `scope=assigned` shows what is waiting for the person's decision, soonest leave first, and is `403` for roles that never decide. `scope=team` shows direct reports' leave that is waiting or approved and hasn't ended, soonest first. `scope=all` shows every sent request, latest leave first, for HR. Both give `404` to a role that can't see other people's leave.

A decision is final for the approver: a second one gives `409 invalid_status_change`. Only HR can change it, with an override. Approving checks the balance again, and rejecting doesn't.

```json
{
  "id": "9f2c...",
  "status": "pending_approval",
  "leave_type": "annual",
  "start_date": "2027-01-04",
  "end_date": "2027-01-06",
  "working_days": 3,
  "note": null,
  "requester": { "id": "0b6f...", "name": "Sara Khan" },
  "approver": { "id": "77aa...", "name": "Maya Chen" },
  "replaces": null,
  "decision": null,
  "actions": ["withdraw", "change_dates"],
  "submitted_at": "2026-12-30T14:05:00Z"
}
```

After a decision, `decision` holds `decided_by`, `decided_at`, `comment` and `is_override`. For a change of dates, `replaces` holds the `id`, `start_date` and `end_date` of the earlier request.

`actions` lists what this person can do with it now: `withdraw`, `change_dates`, `decide`, `assign_approver`, `override_approve` and `override_reject`. Screens show a button for each. The server checks again when one is pressed.

The check route returns every problem at once, so the person can fix them together:

```json
{
  "working_days": 3,
  "allowed": false,
  "problems": [
    {
      "code": "insufficient_balance",
      "message": "You have 2 annual days left and this request needs 3."
    }
  ]
}
```

## Notifications and audit history (step 5)

| Route | Returns |
|---|---|
| `GET /api/notifications` | Own notifications, newest first: `id`, `text`, `created_at` and `read` |
| `POST /api/notifications/{id}/read` | `204` |
| `GET /api/audit` | The newest 200 records the role may see |

The approver gets a notification when leave is sent to them or withdrawn. The employee gets one for each decision, and an override also tells the approver. Nobody is told about their own action.

An audit record has `id`, `at`, `actor`, `action`, `record_type`, `record_id`, `result` (`allowed`, `denied` or `failed`) and `reason`. No route changes or deletes one.

## Policies (step 4, search by meaning in step 6)

| Route | Sends | Returns |
|---|---|---|
| `GET /api/policies` | Nothing | Published policies the person may read. HR and system administrators see all of them |
| `GET /api/policies/{id}` | Nothing | Policy with its details, `file_name` and `can_open` |
| `GET /api/policies/{id}/file` | Nothing | The PDF, for the same people who may read the policy |
| `GET /api/policies/search?q=&mode=` | Nothing | Matching sections: `policy`, `position`, `number`, `heading`, `page`, `score` and `found_by` |
| `POST /api/policies` | A form with `title`, `category`, `version`, `effective_date`, `readers` and the file `pdf` | Policy with status `draft` |
| `PATCH /api/policies/{id}` | `readers` | Policy. HR and system administrators only |
| `POST /api/policies/{id}/publish` | Nothing | Policy. Retires the older version |
| `POST /api/policies/{id}/retire` | Nothing | Policy |

`category` is `leave`, `attendance`, `benefits`, `conduct`, `onboarding` or `other`. `pdf` can have 10 MB at most and must contain text, so a scan is refused.

Search looks only at published policies the person may read, also for HR. It returns the 5 best sections, best first. `found_by` lists the searches that found a section: `semantic`, `keyword` or `metadata`. `mode` is one of those to use only that search, or `hybrid` (the default) for all three. `score` only orders the results: it comes from the ranks, so it doesn't say how sure the search is. `number` is `null` when the heading has none. `page` is where the section starts.

Publishing needs the embedding model and the vector database. When one doesn't answer, it gives `503` and the policy stays a draft. Searching goes on with a backup model, or else with words and metadata only. Then `limited`, next to `items`, is `true`: something may be missing, so finding nothing doesn't mean that no policy exists. Only `mode=semantic` gives `503`. `retired` is final, and its readers can't change.

`can_open` says whether this person may open the PDF. A system administrator sees the details of every policy, to change its readers, but gets `404` for the PDF unless they are one of them.

`readers` is `everyone`, `managers` or `hr`, and is required. See [RULES.md](RULES.md#who-can-read-a-policy).

## Chat (steps 7 and 8)

| Route | Sends | Returns |
|---|---|---|
| `POST /api/chats` | Nothing | New chat |
| `GET /api/chats` | Nothing | Own chats |
| `GET /api/chats/{id}` | Nothing | Messages, sources and steps |
| `DELETE /api/chats/{id}` | Nothing | `204` |
| `POST /api/chats/{id}/messages` | `text` | Stream |
| `POST /api/chats/{id}/actions/{action_id}` | `answer`: `confirm` or `cancel` | Stream |

- The browser sends only the new message. The server loads the earlier ones itself, so nobody can invent chat history.
- The answer to a Confirm card carries only the action's ID. The server uses the details it saved, never details sent back by the browser.
- An action can be answered once, only by its owner, and expires after 30 minutes. The leave rules are checked again before saving.

**Stream format:** Server-Sent Events in the Vercel AI SDK's [UI message stream](https://ai-sdk.dev/docs/ai-sdk-ui/stream-protocol), with the header `x-vercel-ai-ui-message-stream: v1`. We use these parts:

| Part | Meaning on screen |
|---|---|
| `start`, `finish` | The answer begins and ends |
| `text-start`, `text-delta`, `text-end` | The answer's text |
| `data-step` | One line in the Steps panel, updated as it runs. See [Steps](#steps) |
| `source-document` | One entry in the Sources panel. See [Sources](#sources) |
| `data-ticket-offer` | The assistant isn't sure, so offer a ticket to HR. `data.category` is the ticket's category. It comes after the text, and creates nothing |
| `tool-input-available`, `tool-approval-request` | The [Confirm card](#the-confirm-card) |
| `tool-output-available` | After Confirm: the saved request or ticket, as fields |
| `tool-output-denied` | After Cancel: nothing was saved |
| `error` | A plain message that is safe to show, in `errorText` |

Each part is one line of JSON after `data: `. The stream ends with `data: [DONE]`. A failed answer ends with `error` in place of `finish`, and keeps the text that was already sent.

**A refusal comes before the stream.** Once it starts, the status is already `200`. So a chat that isn't yours gives a normal `404` with the usual error shape, and `error` is only for what goes wrong later.

Don't confuse our steps with the SDK's own `start-step` and `finish-step` parts, which we don't use.

Both engines must send the same parts, so the screen never knows which one is running.

`GET /api/chats` returns `id`, `title` and `updated_at`, latest first. `title` is the first question, shortened to 60 characters. It is `null` until something is asked, and the list leaves those chats out. The screen creates a chat when the first message is sent, not when the page opens. `text` can have 4,000 characters at most.

### Steps

```json
{
  "type": "data-step",
  "id": "b81c...",
  "data": {
    "tool": "search_policies",
    "status": "done",
    "started_at": "2027-01-04T14:05:00Z",
    "duration_ms": 812,
    "changes_data": false,
    "facts": {
      "mode": "hybrid",
      "embedding_model": "text-embedding-3-small",
      "sections_found": 4,
      "limited": false
    },
    "source_ids": ["5f0a..."]
  }
}
```

- `id` is beside `data`, not inside it. Sending the same `id` again **replaces** all of `data`, so every update is complete.
- `status` is `running`, `done`, `failed` or `stopped`. `duration_ms` is `null` while running.
- After Stop, the connection is closed and no last update can arrive. The screen marks a running step as stopped, and the server saves the same.

**The server sends facts, and the screen turns them into words.** It builds `facts` from this list and never forwards arguments, results or errors as they are:

| `tool` | Facts |
|---|---|
| `understand_request` | `model`, `service`: `policies`, `profile`, `leave_balance`, `payroll`, `none` or `unrelated` |
| `write_answer` | `model`, `answered`: `false` when the sections didn't answer the question |
| `search_policies` | `mode`, `embedding_model`, `sections_found`, `limited` |
| `get_profile` | None |
| `get_leave_balance` | `year` |
| `get_payroll_summary` | `period` |
| Any tool that failed | Also `problem`: `unavailable` or `timed_out`, and `then`: `tried_again`, `used_backup`, `went_on_without`, or `null` when the answer ended there |

- A fact that isn't known yet is `null`, such as `sections_found` while the search runs.
- `understand_request` and `write_answer` are the two calls to a language model. They are steps too, so the panel shows everything that takes time. A fixed sentence, such as the polite no, has no `write_answer`.
- `model` is the one that really did it, so it names the backup when that one took over.
- `embedding_model` is the model that really compared the question, so it names the backup when that one took over. It is `null` when no model did.
- `year` and `period` are checked first, so a step never repeats the person's own words. `period` is `null` until the latest summary is found, and stays `null` when there is none.
- A salary amount is never in a step.
- Searching for a private policy gives the same facts, counts and words as searching for one that doesn't exist.

### Sources

```json
{
  "type": "source-document",
  "sourceId": "5f0a...",
  "mediaType": "application/pdf",
  "title": "Annual Leave and Vacation Policy",
  "providerMetadata": {
    "hr": {
      "marker": 1,
      "policy_id": "4b15...",
      "code": "HR-LEAVE-001",
      "version": "1.0",
      "number": "4",
      "heading": "Carry-Over Rules",
      "page": 2
    }
  }
}
```

The answer points to a source with its `marker`, such as `[1]` in the text. **Sources come before the text,** one for each section that the model got. So a marker works as soon as it appears, and an answer stopped halfway still has its sources. The Sources panel lists only the ones whose marker is in the text.

Everything of ours goes in `providerMetadata.hr`, because the SDK drops other extra fields. `code` and `number` can be `null`. The screen builds the link from `policy_id` and `page`: `/policies/{policy_id}?page=2`, which already opens the PDF there.

### The Confirm card

`tool-input-available` comes first, with `toolCallId`, `toolName` and `input`, the details to show. Then `tool-approval-request` points to it with the same `toolCallId`. Its `approvalId` is the `action_id` for the route above, and `approvalDescriptor` holds `expires_at`.

### Reopened chats

`GET /api/chats/{id}` returns the messages with the same parts as the stream, so the screen has one way to draw them. Each answer also has `metadata.status`: `done`, `failed` or `stopped`. It is `null` for a question.

```json
{
  "id": "7c40...",
  "title": "Hi there",
  "updated_at": "2027-01-04T14:05:00Z",
  "messages": [
    {
      "id": "e1f2...",
      "role": "assistant",
      "parts": [{ "type": "text", "text": "Hello! How can I help?" }],
      "metadata": { "status": "done" }
    }
  ]
}
```

`role` is `user` or `assistant`, the names that the SDK uses. Sources come first in `parts` and a ticket offer comes last, as in the stream. Steps are added by 7.13.

Access to every source is checked again. When the person can no longer read one of an answer's policies, that answer comes back without its text, steps and sources, and with `metadata.status` set to `unavailable`. That also happens when a policy is retired, for example because a new version replaced it.
