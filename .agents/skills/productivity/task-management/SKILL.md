---
name: task-management
description: Choose and operate the user's intended task or work-tracking system without coupling note, calendar, or project skills to one provider. Use for decisions, ownership handoffs, status reconciliation, creating, capturing, updating, organizing, completing, or linking tasks and commitments; task-manager selection; Inbox placement; quick-add handoffs; GitHub Issues for bugs or implementation work; or deciding between a task manager, home lists, document checklists, and project trackers.
---

# Task Management

Select the task system and placement before using a provider-specific tool. Preserve one authoritative record for each responsibility.

## Selection

Use this priority:

1. The system and destination explicitly named in the current request.
2. Repository, project, or domain instructions that establish the task owner.
3. The existing task or backlink being updated.
4. Current user preferences and live connected systems.

An old note, cross-host entry, remembered preference, or the connector that is easiest to call is a hint, not the current choice. If multiple systems remain plausible and the choice materially changes where the commitment lives, ask. Otherwise use the strongest contextual owner and state the choice.

Apply the user's current routing defaults when no stronger owner is established, and leave an existing record where it already lives.

## Placement and mutation

1. Load the selected provider's owning skill or inspect its live tool schema. Link source material in the selected provider's documented field and format, applying user preferences rather than copying source content. For private sources, include only the brief context needed by the authorized audience.
2. Before creating, inspect existing projects, lists, sections, labels/tags, and nearby related tasks when available, and place the task in the destination that fits. Never default to a generic Inbox when one fits.
3. Search for an existing task and update it when one matches.
4. Preserve recurrence, due dates, deadlines, priority, owners, structure, unrelated labels, and paused work. Update obsolete action-location labels only after verifying the new owner route. Retiming at closeout is covered below. When splitting or reorganizing, keep unfinished requirements in the canonical record or linked successors. Reorganization is not completion. Complete a task when evidence shows its outcome, when the user says it is no longer needed, or when it is a duplicate or was created by mistake; clearing a duplicate or mistaken task you created needs no further approval.
5. Make the smallest authorized mutation and read it back. Report the chosen system and placement.

The current request or an explicit standing grant can cover task creation and routine maintenance. Continue within that scope; draft commitments outside it.

Use realistic next actions and show blocking dependencies. Keep permanent guidance as reference, not tasks. New tasks are due today unless the user gives another date or says later; keep real dates and deadlines, and leave unfinished work's dates as they are.

## Task contract v1

The named project owner maintains one workboard row or plan per delegated outcome and one personal task per distinct user action when needed. A dashboard reads and links these records. A worker reports to the owner unless explicitly assigned the writing role. Refreshing a view grants no source-task writes, including through a parent or helper. Use a plugin-local task file only when the user explicitly chose it for that work.

### One writer per decision

1. Match project, originating chat, requested action, target, revision and approval scope against the owner record, pending requests, open tasks across dates and recent completions. Follow handoff links back to the origin. When no chat exists, use the verified responsible assistant and stable originating workboard or task ID. Keep that identity and authority if a chat is linked later. An inaccessible chat is not an absent one. Never invent a chat link. Compare actual source revisions, excluding IDs embedded in links. Rewording or a new observer does not create a new decision.
2. Reuse the task ID. Suppress a resolved request and recheck authority for changed scope, a different revision or a spent grant. Task completion, a label or an unverified comment cannot authorize a release. Verify the user's decision through the authorized channel for that exact action.
3. On a missed checkpoint, verify the latest owner evidence and nudge that owner once within scope. Ordinary silence or a failed read proves nothing. Surface an urgent verified blocker once without waiting for reconciliation.
4. Only a designated fallback may take over after verifying the owner is stale or unavailable. Record the reason, decision, writer, time and handback condition in the existing workboard. Confirm exclusive ownership before writing. If another writer may still be acting, defer the mutation and reconcile with the lead. Return ownership explicitly.
5. Before writing, recheck the writer, pending operations and destination. After any delay, also reread affected sources and recompute the proposed change, including for a published view. Withhold affected changes when verification fails. Preserve newer user and owner edits. Skip unchanged fields. Use conditional writes when supported. Read back each change and resolve uncertain outcomes before retrying, especially creates.

Keep a separate checkpoint for each source. Advance it only through reconciled records. On an incomplete read, retain the last safe cursor, flag the gap and retry from there. Missing data cannot prove an empty list or completion. Accept each target and revision only against its own criteria and evidence.

### Shared task status

Capture a missing next action only when a user-confirmed commitment or actual dependency makes the owner and outcome clear; search first and leave brainstorming out. Keep one canonical record per responsibility.

- **Next** is ready but not started; **In progress** requires evidence that someone is advancing it. An assignment, open chat or timestamp alone is not proof.
- **Needs owner** means the user can do a specific action or make a decision now. Put the exact ask, verified evidence and next owner up front. **Waiting** names a pending dependency; **Blocked** names what must change to proceed. Neither automatically requires user action.
- **Later or On hold** is deliberately deferred. **Done** requires evidence for this exact acceptance criterion. Use **Status unverified** when coverage is missing.

Keep pickup request, accepted ownership, execution state and machine dependency separate. Use local label and filter mappings; an intake label is not permission. Keep acknowledged ownership while responsible for a waiting item; clear active status when work stops and ownership when handed back. Use a machine label only for an actual requirement. Fall back to short text when the provider lacks a matching field; do not clone the task.

When supported, surface verified agent activity separately from the user's task status. An agent can be actively clearing a prerequisite while the user-facing action stays blocked. Clear the activity signal when the owner finishes a checkpoint, becomes idle, or evidence grows stale; leave a short last result and next step instead.

At each material change, record the current owner, verified outcome, evidence time and next checkpoint in the workboard. Distinguish when work happened from when it was checked. Preserve last verified facts when sources disagree and identify the missing check. Use [native Craft headings and colors](../craft/references/formatting.md#workboard-task-headings) and existing local labels. Use plain status text for an unmapped state. Preserve unrelated tags and dates.

Use project or list descriptions for durable context and canonical links, sections for meaningful work groups, and comments for dated decisions. Use native flags and priority for personal work. Link engineering acceptance to the issue or PR and delegated progress to its workboard. Reconcile recent changes and a bounded backlog slice rather than treating age as evidence or copying all status across tools.

## Closing with the real time

When you complete a one-off, all-day task in the task manager for the user, and evidence shows when the user or the agent started and finished the work in one continuous sitting, give the task that time before closing it so calendar views show when the work happened. This exception applies while the task manager is bound to Todoist; if the binding changes, apply it to the new provider only after the user approves that.

1. Set the task's date and time to the approximate start, and its duration so it ends at the actual finish, to the nearest minute. This moves the due date to the day the work started, on purpose; it is the one exception to preserving due dates. Leave every other field as it is, the deadline included.
2. Read the task back and confirm the time and duration, then complete it.

Close it normally, without retiming, when the timing is unknown or would be a guess, the work spanned a break or was dropped and picked up again, or the duration rounds to zero, rounds to 24 hours or more, or can't be stored. A task with no date is not all-day, so close it normally too. Never retime a recurring task, a task that already has a time, a duplicate, a task created by mistake, or canceled work.

If the timing write is uncertain or saved only one field, re-read the task, then either finish the timing or restore the original schedule, and close it normally. If the restore fails too, close it anyway and tell the user what schedule the task was left with. A failed timing update never blocks a real completion, never creates a second task or calendar event, and never justifies reopening a completed task.

## Writing the task

Write the task as the user would have entered it, with fields carrying what is known instead of prose explaining it.

- **Title:** the action, short and imperative.
- **Fields:** project or list, section, labels, due date, duration and priority carry what they can. Set the ones you know or can sensibly infer from the request and its context, and leave a field empty when nothing fits: a made-up priority or duration is worse than none. Leave what the fields already say out of the description.
- **Description:** only what the user needs at the moment of doing the task: the few crucial details, then links. Leave out the story of the request, what the agent did or checked, and anything the title already says. Often two or three lines; sometimes only links.
- **Links:** each related record gets one labeled link that opens its native app on iPhone: the plan or document (the app link the document tool returns, such as a Craft `craftdocs://` link), the GitHub Issue or PR (its `github.com` URL opens the GitHub app), the source message or page. Use only link forms a tool returned or the user has verified.
- **Tasks an agent raises for the user:** add a link to the chat that raised it and to the related plan or Issue, so the task shows what it belongs to. Use the host's own link to the session when it gives one. Otherwise the agent bus prints a verified one: `codex-buddy-mcp --agent link --to <handle> --platform ios --markdown` (the helper ships inside the Codex Buddy Host app; `--agent peers` lists handles). With no verified link, name the chat by its title.
- **Steps:** checklist steps are subtasks or a linked checklist, not a numbered description.

## Decision detail

For a complex choice, use a section or nested page in the existing private Craft plan. Title it with the decision in the user's words. Lead with the exact action, target, revision and scope. State the recommendation and why, material alternatives and tradeoffs, what waits, and how to act. Link evidence and the originating chat when available. Include a deadline only when real. Record the verified answer, scope and time there.

Keep the personal task short. Link to the decision and verified origin, and link back to the task from the plan. For a threadless origin, name the responsible assistant and link the original record. Check that each link opens the intended item on the user's device and distinguish read-only access from a working reply or approval route. If unverified, name the destination and the gap. Never invent a link.

## Owner-decision cards and human action location

1. First verify what the owner must personally do and which available route actually supports it. Keep the agent's execution and follow-up in the owning plan or Issue. If agent work can proceed after a phone approval, the owner's task is to approve, not to run the work.
2. Find or update the canonical task for that ask. In an authorized private plan, daily view, or status message, show a compact card that links to it, not a second actionable checkbox or backlog entry. Give the exact ask (action and target, or the decision and material options), the owner, why it blocks progress, where the owner acts, and verified links to the task, the originating chat, and the related plan or Issue when available. Include a by-time or deadline only if real; a routine "due today" task is not a deadline. Show separate agent follow-up only if useful. In public or unverified-audience updates, use a public-safe summary instead of the private card: omit private task, chat, and plan links; host names and topology; and sensitive blocker details.

   **Card layout:** `<exact ask> | Owner: <role> | Where: <verified requirement> | By: <real deadline, if any> | Blocks: <dependency> | <task and source links>`.

3. Classify the owner's step using the least restrictive verified option. Apply only existing labels that local routing configures for the requirement; otherwise use a short description. Don't expose private labels or host names in public records.

   | Owner requirement | Schematic example | Task labeling |
   | --- | --- | --- |
   | Phone is sufficient | Confirm the specific change from a mobile-accessible review screen | No computer or host label |
   | Any suitable computer | Use a desktop-only control that isn't tied to one machine | Use the local human-computer label; no host label |
   | Specific host | A local prompt must be acted on at the machine that displays it, with no authorized alternative | Use the local human-computer and specific-host labels as configured |
   | Agent runs on a host | An agent runs the check on a remote build machine after the owner's separate approval | Record the execution host with the agent's work; don't use it as an owner-task label |

   When a verified route changes, replace only obsolete routing labels, even while the task is open; for example, remove the former computer and host labels when phone is sufficient. If the route is unverified, say what remains unknown rather than guessing a host. If there are two genuinely distinct owner actions, distinguish the exact asks; don't turn one approval into a task per surface or agent follow-up.

4. While the owner’s action is still required, keep the card active and update the blocker or dependency as it changes, even if a workaround unblocks part of the agent’s work. Clear the card and remove obsolete blocker labels only when the owner’s exact ask is resolved or no longer needed; record the outcome. Complete the existing task only when its own action is resolved, following the closeout timing rule above when eligible. Don't mark the agent's implementation finished on the strength of the owner's response alone.

## Ownership boundaries

- For project bugs, features, and substantial coding work, the owning repository's issue tracker is authoritative for the implementation plan, acceptance criteria, decisions, and delivery history.
- A workboard row or plan page (see the plan-execution skill) tracks progress on agent work and links each repository item to its Issue. It is never the destination for an Issue's implementation detail, acceptance criteria, or delivery history.
- A personal task-manager item may coexist with a GitHub Issue to track when the user plans to work on it. Keep that item short, link it to the Issue, and do not copy the Issue's technical plan into it.
- Require evidence for the outcome being claimed. Completing a personal task does not prove implementation or acceptance; closing an Issue needs its own authority and evidence.
- Use a document-local checklist only once that document system has been selected as the task surface.
- Cross-host context may explain routing, but it is supplementary and possibly stale; verify the selected task system live before writing.
