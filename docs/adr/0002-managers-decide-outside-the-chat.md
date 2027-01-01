# Managers decide outside the chat

A leave decision is a database change made on the manager's own screen, through a route that checks who is signed in. The assistant has no tool for it, so no prompt can approve a request. The chat ends once the request is `pending_approval`.

## Considered options

- **Keep the chat paused until the manager answers.** Agent frameworks support this, but a chat could stay paused for days, and the balance or the approver may change meanwhile.
- **Give the assistant an approve tool with checks.** Then safety depends on every check being right, every time.

## Consequences

- The employee's Confirm button is the only pause inside a chat.
- The employee learns the decision from a notification inside the app or by asking for the status.
- The code keeps deciding apart: `LeaveDecisionService` for screens, `LeaveService` for screens and the assistant.
