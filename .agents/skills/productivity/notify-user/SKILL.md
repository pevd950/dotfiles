---
name: notify-user
description: "Send one structured routine handoff through native Codex Buddy, or ActionBuddy as a fallback when Buddy was definitely not sent; use for completion, blocker, or ready-for-review. Poke is a separate explicit route."
---

# Notify User

The single caller-facing notification skill. Prefer the native Codex Buddy MCP tool; use the CLI only for a targeted fallback or a specifically requested other provider.

This handoff is separate from an agent's own native turn notifications (for example Codex Desktop/TUI/`notify`-hook notifications), which stay automatic.

`actionbuddy-notify` and `poke-notify` are provider implementations (repair docs + helpers). Codex Buddy custom notify remains Host/MCP-owned and requires explicit approval for the specific send or existing Host opt-in for the actual calling harness.

## Fields

Pass the rich shape once. Adapters degrade:

| Field | CLI | Notes |
| --- | --- | --- |
| title | `--title` | Your agent name and the title of the thread or session you are in, as `<agent> · <thread title>`, for example `Codex · Stuff holiday sharing` (script default `Codex`). Buddy allows 120 bytes, so shorten a long thread title; with no thread title, use the project and a few words on the task. ActionBuddy + Buddy; Poke folds into the paragraph |
| subtitle | `--subtitle` | Status or reason, for example `Ready` or `Blocked` (script default `Codex`). ActionBuddy + optional Buddy (≤160 bytes); Poke folds |
| message / body | `--message` (required) | Phone-readable handoff; Buddy ≤560 bytes |
| destination | `--destination` | Optional HTTPS or portable `codexbuddy:` URL (Buddy only) |
| callerNamespaceID | `--caller-namespace-id` (default `notify-user`) | Buddy idempotency; keep stable per task/assistant |
| notificationID | `--notification-id` | Buddy idempotency; reuse only for retries/corrections |

Write a concise handoff: status, concrete context, plain-text URLs (not Markdown), and the next action — or say none is needed. Keep secrets out of the text; it transits provider services and a local temp file.

## Workflow

1. Compose the fields above. For a normal handoff, call native `buddy_send_custom_notification` with `title`, optional `subtitle`, `body`, a stable `callerNamespaceID` (e.g. `notify-user`), and a unique `notificationID` for this event. If needed, pass a safe HTTPS or supported portable Buddy deep link in `destinationURL`. Preserve both IDs and the destination for an exact retry. Use actual `harness` identity, never another harness's. Omit `standing` for explicit user approval of this send; set `standing: true` only when the user has already enabled **Notifications without asking** in Codex Buddy Host for the actual harness. The Host enforces this setting and its rate limit.
2. Accepted/sent/pending or already accepted: do not send via any second provider. A timeout, transport exception, or unknown outcome is `indeterminate`, not permission to send a duplicate. Stop on denial, `not_opted_in`, or `standing_rate_limited`; do not route around those controls. If the native tool is unavailable before invocation, if you lack approval and do not have a verified standing opt-in so you have not attempted the Buddy send, or if Buddy explicitly and unambiguously reports that no request was accepted for a non-policy reason, use the following **only if ActionBuddy is already authorized for this notification**:

```bash
python3 "$HOME/.agents/skills/productivity/notify-user/scripts/send_notification.py" \
  --send --provider=actionbuddy --json --title="<agent> · <thread title>" --subtitle=Ready --message="..."
```

Use `--check --provider=actionbuddy` for a dry run; it does not test the Buddy MCP route. Prefer `--flag=value` so a body like `--check` is not parsed as a new option. Never retry an indeterminate ActionBuddy send through another channel.
3. Report `sent` only for a confirmed send, `pending` for an accepted Buddy send not yet confirmed, `fallback sent` for confirmed ActionBuddy fallback, or `indeterminate` / `failed` as applicable. Continue the main task and its durable writes if notify fails. Do not trigger Poke automatically; use `--provider=poke` only when Poke was specifically requested. Legacy scripts that omit `--provider` still fan out and must not be used for new routine handoffs.

## Provider config

Providers are an ordered list with enable flags. Bundled default:

`~/.agents/skills/productivity/notify-user/config/providers.example.toml`

- ActionBuddy: enabled
- CodexBuddy: enabled (soft-skips when Host/MCP is unavailable)
- Poke: enabled (soft-skips when `POKE_API_KEY` is unset)

Override with `$XDG_CONFIG_HOME/notify-user/providers.toml` or `NOTIFY_USER_CONFIG`. See the [example provider config](config/providers.example.toml).

## Provider behavior

**ActionBuddy** — wraps `actionbuddy-notify` (`shortcuts run` + structured Shortcut Input). Missing Shortcuts DB / non-macOS → `skipped`. Sqlite TCC / unreadable DB → warn and still `--check` via `shortcuts list` / `--send` via `shortcuts run` (`checked` / `indeterminate` / `sent`; sqlite access never fails the fan-out). `shortcuts run` timeout → `indeterminate`. Repair the shortcut with the `actionbuddy-notify` skill.

**CodexBuddy (CLI adapter)** — probe-only by design; use the native MCP tool described above to send. Soft-skip when `codex-buddy-mcp` / Host config is absent. Field-limit or ID/destination mismatches also skip (they must not fail `--check` while this adapter cannot send). Native MCP uses the approval or Host opt-in above. This adapter never invokes that MCP tool and never talks to the Host over an invented HTTP/CLI send path. Do not set an env var or flag to bypass the gate.

**Poke** — wraps `poke-notify` after folding title/subtitle into one `message`. Enabled by default. Soft-skip when `POKE_API_KEY` is unset; the key is read from the environment.

Fan-out tries every **enabled** provider and soft-skips unavailable ones. `fallback sent` means the first enabled provider **failed** and a later **enabled** provider succeeded.

## Failure handling

- If a sandbox error definitely prevented invocation, retry the same validated payload with the session's approved escalation when policy permits. Never retry an indeterminate ActionBuddy send. For a Buddy retry, use the same IDs and destination so the Host can deduplicate. If delivery remains unresolved, report a redacted blocker and continue.
- Report a Codex Buddy handoff as sent only when Buddy MCP actually sent it under its approval or standing rules (outside this script).
- Report per-provider lines plus one `notification_status`; leave helper stderr out, since it may contain secrets.
