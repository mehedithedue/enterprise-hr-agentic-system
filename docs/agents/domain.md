# Domain docs

How the engineering skills should use this repo's documentation. It has a single context: one glossary and one set of decision records.

## Before exploring, read these

- **[GLOSSARY.md](../../GLOSSARY.md)**: what our words mean.
- **[docs/adr/](../adr/)**: decision records that touch the area you're about to work in.
- **[docs/RULES.md](../RULES.md)**: permissions and leave statuses. It is the source of truth for both.

## Use the glossary's vocabulary

When you name a domain concept in a ticket title, a proposal or a test, use the term from `GLOSSARY.md`. Don't use the words it says to avoid.

If a concept isn't there, either the project doesn't use that word, so choose another, or there is a real gap, so raise it with `/domain-modeling`.

## Flag conflicts

If your output contradicts a decision record or `RULES.md`, say so instead of silently overriding it:

> _Contradicts ADR 0002 (managers decide outside the chat), but worth reopening because..._
