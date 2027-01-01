# Design direction

**Status: agreed.** The colour values live in `frontend/src/index.css`.

## The idea

- **Product:** one place where employees get HR answers, see their own records and ask for leave, while people keep every decision.
- **Character:** calm, exact, on your side.
- **World:** the office wall planner and the ink stamp on a paper form.
- **Moments:** leave is drawn as days on a planner strip, with weekends and holidays faded, in the balance view and on the Confirm card. The My leave page shows a full year of the same planner, with the person's own leave. The profile page shows the person's staff card.
- **Signature:** the stamp. "Approved" or "Rejected" appears as an ink stamp with the person's name and date, only after a person decides. The assistant's own work never gets one, so the main rule of the product is visible.

```
 +- Annual leave, 3 days -----------------------+
 |  Mon   Tue   Wed   Thu   Fri   Sat   Sun     |
 | [ 4 ] [ 5 ] [ 6 ]   7     8     .     .      |
 |  17 days left, 14 after this                 |
 |                      [ Cancel ]  [ Confirm ] |
 +----------------------------------------------+
```

## Colour

- Backgrounds, borders and text are neutral grey. People look at this for a long time.
- One accent, petrol ink `#0e5a6b`, marks the main action and the current selection. Printed things (the wall planner, the staff card) use it as their ink. Nothing else does.
- Green and amber only mean approved and pending. Red means rejected, and also marks an error, such as a wrong form field. Words always go with the colour.
- No gradients, glows, gradient text or emoji.

## Type, space and icons

- Instrument Sans, in weights 400 and 500. Numbers line up (`tabular-nums`).
- Sizes: 12, 14, 16, 20 and 30. Sentence case everywhere.
- Spacing in steps of 4. Menu rows are 36 tall, cards have 20 to 24 of padding.
- Corners: 8 for controls, 12 for cards, 16 for panels.
- The logo is the HR icon in `frontend/public/` next to the product name.
- Lucide icons at 16 with a 1.5 stroke, in the text colour. None as decoration.

## Layout

- Menu on the left (256), the page in the middle, and a side panel on the right (320) when one is open. On small screens the menu opens from the top bar, and a side panel moves above the list it belongs to. [The assistant](#the-assistant) is the exception: its panel opens over the chat, because above it would push the chat down.
- One main action per view.
- The sign-in page is only the logo and the form. While developing, the demo logins are listed below it.
- An action that takes something away asks once more, in place, and starts on Cancel.

## The assistant

Calm, quick and trustworthy. Someone in a hurry reads only the answer. Someone curious sees what was checked, and where the answer came from, in one click.

- **Not a cockpit:** no raw JSON, SQL, token counts, gauges, log stream or wall of badges.
- **Not a cheap demo:** no bare text box, bouncing dots, robot avatar, sparkle icon, or "Thinking..." with no facts behind it.

```
 +--------+---------------------------------+------------------+
 | Menu   | Carrying over leave      Chats  | Steps         x  |
 |        |                                 | v Searched       |
 | [Ask]  |      Can I carry over leave?    |   policies 0.8 s |
 |        |                                 |   4 sections     |
 |        | Yes, up to 5 days, used by      | v Checked your   |
 |        | 31 March. [1]                   |   balance  0.1 s |
 |        | 2 steps, 1 source               | Sources          |
 |        |                                 | 1 Annual leave   |
 |        | [ Ask a question    Mic  Send ] |   Carry-Over     |
 +--------+---------------------------------+------------------+
```

### Opening it

- The pages are `/assistant` and `/assistant/:chatId`. The normal menu stays, so refresh, Back and links work. No mode switch or floating bubble.
- "Ask the assistant" is at the top of the menu, under the logo, with a quiet `Ctrl K` or `⌘K`. It is a white raised control, because pages such as My leave already have one petrol main action. On small screens it is in the top bar too.
- The shortcut works on every signed-in page and puts the cursor in the message box.
- The button and the shortcut need the `chat.use` permission.

### Layout

| Width | Steps and Sources |
|---|---|
| 1280 and more | A third column, 320 wide |
| 640 to 1279 | Opens over the chat, from the right |
| Under 640 | Fills the screen |

- The chat uses the full height, and never becomes a narrow strip. Answers are at most 720 wide. The message box stays at the bottom.
- A panel that opens by itself never takes the cursor out of the message box.

### Empty

- One short heading, one line on what it can do, and three questions as plain rows. Clicking one sends it. A question is hidden when the person lacks its permission.
  - How much annual leave do I have left?
  - Can I carry unused leave into next year?
  - Show my latest payroll summary
- In step 7 that line says it can only look things up. From step 8 it says nothing is submitted until you press Confirm. It never mentions approving: see [ADR 0002](adr/0002-managers-decide-outside-the-chat.md).
- No side panel until there is something to show.

### Chat

- The person's message is a quiet `raised` block on the right. The answer is plain text on the page, with no bubble and no avatar.
- Something changes within 100 ms of sending. While it works, one line names the current step. Afterwards that line becomes "2 steps, 1 source", and opens the panel for that answer.
- Send becomes Stop while it works. Stop keeps the text so far and marks it "Stopped". It never undoes something already saved. Leaving the page during an answer does the same.
- The page follows new text only when the person is at the bottom. Otherwise it shows "Jump to latest".
- Text from the model is untrusted: no raw HTML, no remote images, and no links except ones the app builds.
- "Chats" in the header opens the old chats in the place of Steps and Sources, latest first. There is no second sidebar. A chat is named after its first question, shortened, with the time it was last used. Choosing one, or asking something, closes the list.
- Deleting a chat asks once more under its name, and starts on Cancel. Deleting the open one starts a new chat.
- When the assistant isn't sure, a button "Ask HR" under the answer opens the new ticket form on the Support page, with the category filled in. Nothing is sent until the person sends the form.
- An old answer that used a policy the person can no longer read becomes "This answer is no longer available", without its steps and sources. The line is the same whatever the reason.

### Asking by voice

- A quiet microphone button, "Ask by voice", is beside Send. The microphone is off and nothing is loaded until someone presses it.
- While it listens, the button says "Done", and a line above the box shows the seconds and that the voice stays on this device. Nothing pulses. Send waits, but Stop still works.
- The words go into the message box, after anything already typed, with the cursor there. **They are never sent by themselves:** the model can mishear, so the person reads them first.
- It turns itself off after 2 minutes, and when the person leaves the page.
- No permission, no microphone, silence and a failure each get one plain sentence, and typing always works. A browser that can't record doesn't show the button.
- English only.

### Steps and Sources

One panel with two sections, one above the other, and no tabs. It shows the selected answer, which is the newest unless the person chooses another.

- From 1280 wide, it opens when the first step starts. Once closed it stays closed, and the browser remembers that.
- A step shows what was done, never the model's hidden reasoning. Nothing loops or pulses.

| A step is | It shows |
|---|---|
| Running | What is happening now, and the seconds after the first 2 |
| Done | A plain name, one short result and its time |
| Failed | What happened and what the assistant did next, in normal text colour. Red only when the whole answer failed |
| Stopped | That it was stopped |

- Reading the question and writing the answer are steps too, because they take the most time.
- A thin line joins the steps in the order they happened.
- There is no "pending" state, because the assistant doesn't know its next steps. Each state has an icon and words, never only a colour.
- Under each step are up to 5 labelled facts chosen for that tool, such as the tool's name, search mode, model used, sections found, leave year or pay period. They are open at first, and can be folded away. [API.md](API.md#steps) has the list.
- When search was limited, its step says so, and the answer never claims that no policy exists.
- Only a step that changes data gets a label: "Needs your Confirm".
- Source markers in the answer are small numbered buttons, at least 24 by 24. Clicking one opens the panel and highlights that source: policy title, policy ID, version, section and page, with a link to the PDF at that page.

### Confirm card

It is in the chat, never in the side panel, and uses the planner strip above. It never looks like an approval and never gets the stamp.

### Keyboard and motion

- Enter sends and Shift+Enter adds a line. Enter doesn't send while an input method is still composing a word.
- Esc closes the open panel and returns to what opened it. It never leaves the page or stops an answer.
- The panel takes about 200 ms with `--ease-out`, and only its position and opacity move, never its width.
- Short updates such as "Searching policies" and "Answer ready" go in one `role="status"` element. Words that stream in are never announced one by one.

## Words and motion

- Say what happened and what comes next: "Sent to Maya Chen. You'll see the decision here".
- Never write "approved" for something that is only submitted.
- Motion lasts 120 to 300 ms and explains a change. The stamp may land once. Nothing loops, and reduced-motion settings are respected.

## Every screen must

- Work with a keyboard, show focus, and reach 4.5 to 1 contrast for text.
- Have a loading, an empty and an error state.

Starting values are adapted from [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky, CC BY 4.0.
