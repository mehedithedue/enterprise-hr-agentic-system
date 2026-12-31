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
- Green, amber and red only mean approved, pending and rejected. A word always goes with the colour.
- No gradients, glows, gradient text or emoji.

## Type, space and icons

- Instrument Sans, in weights 400 and 500. Numbers line up (`tabular-nums`).
- Sizes: 12, 14, 16, 20 and 30. Sentence case everywhere.
- Spacing in steps of 4. Menu rows are 36 tall, cards have 20 to 24 of padding.
- Corners: 8 for controls, 12 for cards, 16 for panels.
- The logo is the HR icon in `frontend/public/` next to the product name.
- Lucide icons at 16 with a 1.5 stroke, in the text colour. None as decoration.

## Layout

- Menu on the left (256), chat in the middle, Steps and Sources in a narrow panel on the right (280). Steps is a plain vertical list: a tick, the step's name, and one quiet line of detail. On small screens the menu opens from the top bar, and a side panel moves above the list it belongs to.
- One main action per view.
- The sign-in page is only the logo and the form. While developing, the demo logins are listed below it.
- An action that takes something away asks once more, in place, and starts on Cancel.

## Words and motion

- Say what happened and what comes next: "Sent to Maya Chen. You'll get a message about the decision".
- Never write "approved" for something that is only submitted.
- Motion lasts 120 to 300 ms and explains a change. The stamp may land once. Nothing loops, and reduced-motion settings are respected.

## Every screen must

- Work with a keyboard, show focus, and reach 4.5 to 1 contrast for text.
- Have a loading, an empty and an error state.

Starting values are adapted from [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky, CC BY 4.0.
