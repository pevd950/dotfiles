---
name: notify-user
description: "Send one routine blocker, completion or review handoff through the designated dispatcher. Prefer native Codex Buddy. Use ActionBuddy for authorized fallback and Poke on explicit request."
---

# Notify User

Keep the main work moving if delivery is unavailable. Automatic turn alerts are separate. Check the source task, current revision, prior alerts and owner before dispatch. Keep the title, status and next action phone-readable. Exclude secrets. Buddy limits title, subtitle and body to 120, 160 and 560 UTF-8 bytes.

## One owner and one receipt

Route every producer to the same trusted dispatcher account on one host. Use the exact canonical source task ID, event type and material revision supplied by the owner across routes, chats and producers. Set `note.event` to that triple and `note.notification_id` to `receipts.event_id(*note.event)`. The CLI derives the same ID and rejects aliases. Keep the same caller namespace, harness, destination and payload. A new attempt is never a new event. Use a separate event for a genuinely new decision.

The dispatcher uses [receipts.py](scripts/receipts.py) at `~/.local/state/notify-user/events.sqlite3` on local storage. Only the owner provisions it once with `initialize()`. Other hosts forward the event to that owner. Hold if routing, the ledger or consent is unavailable. Never create a replacement database after a failed read or sync SQLite between hosts.

1. Verify current authority at the original source and check for holds. A reminder instruction makes a handoff due. Buddy requires explicit approval for this send in the calling chat or the actual harness enabled under Codex Buddy Host → Notifications without asking. Verify in those settings or a supported authoritative readback. A healthy Host or enabled adapter is insufficient.
2. The trusted owner alone calls `prepare(note, spec, harness, consent, proof, expires)` with the exact CLI Notification, enabled ProviderSpec, real harness, consent kind below, verified source reference and short Unix expiry. Retain the exact original payload, provider spec and source evidence privately for reconciliation, even if the active configuration changes. The ledger hashes the reference and payload binding. It serializes cooperative producers and cannot authenticate a caller sharing the account. Use a trusted dispatcher with controlled configuration and helpers. Recheck holds before claiming. Record a revoked ready grant as held.
3. Inspect with `--status --task=… --event-type=… --revision=…` without probing or dispatching. A failed preflight reports unavailable and leaves the event ready for a fresh check. Only a ready event can change routes. After re-verifying consent and source state, call `prepare` with `replace_version` equal to its observed version to renew expiry or select an independently authorized route. A conflicting claim or version change stops replacement.
4. Claim immediately before dispatch. Only the winning process may invoke the selected route. A committed claim survives process death. Existing receipts suppress new attempts. Reconcile a missing result with the original provider and exact IDs. The owner calls `record(note, spec, harness, outcome, evidence)` with the verified result reference. Never expire an in-flight claim or substitute another route because a receipt is missing.

| Evidence before or after dispatch | Owner action |
| --- | --- |
| Explicit approval in this chat | Prepare Buddy with `chat`. Omit standing. If the native caller has no matching harness, use `unknown` only with this grant. |
| Verified harness opt-in | Prepare Buddy with `host-opt-in`. Use standing true. The Host enforces limits. |
| Consent denied or unclear | Hold. No fallback. |
| Exact Host response of `not_opted_in` or `standing_rate_limited` to a standing attempt | Stop. Only the owner can call `host_refusal(note, spec, harness, version, code, evidence)` with the verified response and version saved before that call. Once resolved, fresh consent and matching version permit reauthorization of the identical Buddy binding only. |
| Buddy unavailable before any claim and independently authorized fallback | Prepare only ActionBuddy with `authorized-fallback`. |
| Explicit request for Poke | Prepare only Poke with `explicit-poke`. |
| Accepted, pending or duplicate acceptance | Record pending until confirmed sent. |
| Timeout, ambiguous error or interruption | Keep indeterminate or in flight. Reconcile the same IDs. No automatic retry. |
| Confirmed success or definitive rejection | Record sent or held respectively. No automatic reopening. Reconcile any exceptional provider-side retry under the same IDs. |

## Entry points

Inventory enabled adapters with `--check`. A named probe requires a positive result. Native Buddy probes validate local hints and fields only. For Claude, pass `--harness=claude` to include its user-level Buddy registration. When database access is unavailable, a listed Shortcut permits an independently authorized fallback. Preserve the wiring warning even on success. This confirms execution only. Example syntax for a named probe:

```bash
python3 "$HOME/.agents/skills/productivity/notify-user/scripts/send_notification.py" \
  --check --provider=actionbuddy --json --title="Agent · Project" --subtitle=Ready --message="Review the change."
```

For prepared events include the exact fields, `--task`, `--event-type`, `--revision`, `--caller-namespace-id` and `--harness`. Confirm native tool availability before reservation. `--reserve-buddy --provider=codexbuddy` checks local hints before claiming. Missing hints leave the event ready. A positive probe cannot prove live Host availability or consent. Call native `buddy_send_custom_notification` only for a fresh `reserved` result with matching consent. Save the in-flight version with `--status` before invoking Buddy. Pass the same IDs, actual harness and exact fields. The CLI never sends through Buddy.

For a prepared CLI route use `--send --provider=actionbuddy` or `--send --provider=poke`. The dispatcher probes only the selected helper before sending. Exit 0 reports checked, reserved or sent according to mode. Exit 1 means held, invalid or unavailable, 2 means usage error, 3 means pending or possible delivery. Inspect the receipt after any interruption or error. Poke HTTP acceptance alone leaves delivery pending.

The [example](config/providers.example.toml) lists available adapters. Override with `$XDG_CONFIG_HOME/notify-user/providers.toml` or `NOTIFY_USER_CONFIG`. ActionBuddy needs a working Shortcut and Poke needs its configured key. Report redacted results.
