---
name: poke-notify
description: "Provider implementation behind the notify-user skill (Poke inbound webhook). Use only to repair the Poke webhook helper or when the user explicitly asks for Poke."
---

# Poke Notify (provider)

Backend for the notify-user skill. Routine completion, blocker, and ready-for-review relays go through notify-user, not this skill.

Use Poke only for an explicit request via the notify-user dispatcher. A missing `POKE_API_KEY` blocks that route. Poke is a relay/messenger, not the reviewer or executor of the task.

## Requirements

- Endpoint: `https://poke.com/api/v1/inbound/api-message`, auth `Authorization: Bearer $POKE_API_KEY` (read from the shell environment).
- Payload must include a non-empty `message`. The helper makes an outbound HTTPS request and may need network permission in restricted sandboxes.

## Message shape

notify-user folds `title` / `subtitle` / `message` into one paragraph before calling this helper. Write a complete handoff.

`For the user from <agent>: <status/update>. Context: <one-line handoff>. Links: <label> <url> [| <label> <url>]. Next step: <review/merge/respond/etc>. No action needed from you beyond relaying this message.`

- One compact paragraph; URLs as plain text (not Markdown) so they stay clickable; only real links (PRs, issues, CI runs, docs, designs) — omit empty sections.
- If a review is requested, say what kind: review PR, answer blocker, inspect CI, read issue context. If no action is needed, say so.
- If the handoff depends on local-only context, summarize it; the recipient reads on a phone and cannot open local paths.
- Give context with every request: a bare imperative like `go to the laptop` makes Poke infer the wrong role.

## Repair / direct helper

```bash
python3 "$HOME/.agents/skills/productivity/poke-notify/scripts/send_notification.py" --check --message "..."
```

Reconcile uncertain sends against the original dispatcher receipt. A webhook response confirms acceptance only.
