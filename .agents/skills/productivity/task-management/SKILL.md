---
name: task-management
description: Choose, capture, place, update, link and close tasks. Use for Inbox or quick-add requests, status, decisions, delegated approvals, handoffs and ownership across task systems, home lists, document checklists and GitHub Issues.
---

# Task Management

## Selection

Use the explicit destination, established project owner, existing task or backlink, then current defaults in that order. Verify live. Ask only if ambiguity changes the commitment or its home. Use document checklists and plugin-local files only when selected for this work. Capture a confirmed action or concrete dependency with a clear owner and outcome. Keep exploration and reference material separate.

## Placement and mutation

Inspect the provider skill or schema and nearby projects, lists, sections, labels and tasks. Prefer the matching destination over Inbox. Act within current or standing grants and draft other commitments. Report placement. Default new tasks to today unless dated otherwise or deferred. Preserve recurrence, dates, deadlines, priority, structure, unrelated labels, owners and holds. Carry unfinished requirements into linked successors. Close proven outcomes, user cancellations, duplicates and mistaken creations directly.

## Task contract v1

One project owner maintains the row or plan. Workers report to that owner. Dashboards and their helpers read and link source tasks, reporting discrepancies to the owner. For [delegated authority and delivery](../../ops/cross-host-context/SKILL.md#shared-coordination-desk), verify the original scope before acting.

### One writer per decision

1. Match project, origin, action, target, actual revision and scope across the owner record, pending creates, open tasks across dates and recent completions. Trace handoffs. Ignore rewording and observers. Keep chat, record and target IDs in links, including query parameters. Ignore only tracking metadata when comparing links. Verify revisions at the source. For a genuinely threadless origin use verified assistant plus stable original record ID, retained when linked later. Keep inaccessible chats as known origins.
2. Reuse the task ID. Reconcile uncertain creates before retry and suppress resolved replays. Recheck authority for changed action, target, revision, scope or spent grants. Require verified release authority separately from completion, tags or comments.
3. Check latest progress before one nudge per missed checkpoint. Silence or failed reads leave coverage unknown. Surface urgent confirmed blockers once immediately.
4. Only the designated fallback may take over a verified stale or unavailable owner. Log reason, decision, writer, time and handback condition on the workboard. Confirm exclusivity or defer to the lead. Return ownership explicitly.
5. Recheck writer, pending operations and destination. After delays reread affected sources too and recompute even for views. Withhold unverifiable changes. Preserve newer edits, conditionally write only changed fields, read back and reconcile before retry.
6. Advance each source cursor only through reconciled records. Flag gaps and retry from the last safe cursor. Accept each target and revision on its own evidence.

### Shared task status

Intake tags request pickup. Track acceptance separately from activity and machine need. Retain ownership while waiting until handback. Show verified prerequisite activity independently of the user task. Clear it at checkpoint, idle or stale evidence, leaving result and next step.

Use [native Craft headings and colors](../craft/references/formatting.md#workboard-task-headings), local labels and filters, plain text for unmapped states. Next means ready, In progress requires active work, Waiting names a dependency, Blocked the required change, Later a deferral, On hold a pause. Done needs matching evidence. Use Status unverified for gaps.

On workboards and standalone plans, use Needs owner on a step only when the user must act and can do so now. If an agent must prepare options or meet another prerequisite first, mark the step Waiting and name the dependency. Defer creating a personal task for that prospective decision until the user can act. Honor explicit task requests and scheduled commitments.

For workboards and standalone plans, the designated writer reuses or creates one task per user action in the routed system, links the evidence and verifies links both ways. Keep unresolved tasks open. If blocked again, preserve the task ID, dates and unrelated labels. Do not duplicate Reminders items in Todoist.

For Todoist tasks only, use the existing human-required label named by routing. Apply it when the user can act. If an agent must act first, remove it only if present. If routing names no existing label, record the gap in the plan without creating or substituting a label.

On material changes log owner, outcome, work and verification times and next checkpoint. Keep the last verified facts and name missing checks. Reconcile recent changes and a bounded backlog slice. Put durable context and links in project descriptions, groups in sections, dated decisions in comments. Use native flags and priority.

## Closing with the real time

When you complete a one-off, all-day task in the task manager for the user, and evidence shows when the user or the agent started and finished the work in one continuous sitting, give the task that time before closing it so calendar views show when the work happened. This exception applies while the task manager is bound to Todoist; if the binding changes, apply it to the new provider only after the user approves that.

1. Set the task's date and time to the approximate start, and its duration so it ends at the actual finish, to the nearest minute. This moves the due date to the day the work started, on purpose; it is the one exception to preserving due dates. Leave every other field as it is, the deadline included.
2. Read the task back and confirm the time and duration, then complete it.

Close it normally, without retiming, when the timing is unknown or would be a guess, the work spanned a break or was dropped and picked up again, or the duration rounds to zero, rounds to 24 hours or more, or can't be stored. A task with no date is not all-day, so close it normally too. Never retime a recurring task, a task that already has a time, a duplicate, a task created by mistake, or canceled work.

If the timing write is uncertain or saved only one field, re-read the task, then either finish the timing or restore the original schedule, and close it normally. If the restore fails too, close it anyway and tell the user what schedule the task was left with. A failed timing update never blocks a real completion, never creates a second task or calendar event, and never justifies reopening a completed task.

## Writing the task

Use a short imperative title. Use native labels for required machines. Explain the dependency in the description. Omit host prefixes from titles. Keep names that identify the target of the action. Fill supported fields from evidence and context. Leave unknowns empty. Include only essential details and labeled links in the provider’s documented format. Use undated subtasks or a linked checklist for steps.

Link the plan or Issue, source and raising chat once each. Verify the iPhone destination using returned native links, such as Craft’s app link or the GitHub URL. Use the host session link or `codex-buddy-mcp --agent link --to <handle> --platform ios --markdown` (find handles with `--agent peers`). For threadless work name the assistant and link the origin. If unavailable name the destination and gap. Distinguish a read-only view from a verified reply route.

## Decision detail

Title a section or page in the existing private Craft plan in the user’s words. Lead with action, target, revision and scope. Give recommendation, why, options, tradeoffs, what waits, evidence and how to act. Cross-link the task and plan. Record the verified answer, scope and time.

## Owner-decision cards and human action location

Link one personal task per distinct user action. Show a private card in authorized views. Public or uncertain audiences get a sanitized summary without private links, host details or sensitive blockers.

`<ask and options> | Owner: <role> | Where: <verified route> | By: <real deadline only> | Blocks: <dependency> | <task and source links>`

Apply the least restrictive verified route. Phone needs no machine label. Any suitable computer uses the local computer label. A specific host requires both labels when configured. Otherwise use plain text. Keep the agent’s host on its plan. Replace only obsolete routing labels as requirements change. A workaround leaves outstanding asks active. On resolution record the outcome, clear the card and obsolete blockers and close the eligible task.

## Ownership boundaries

GitHub Issues own technical plans, decisions, history and acceptance. The linked workboard tracks agent progress. Personal tasks track only user time or action. Verify each completion and its authority separately.
