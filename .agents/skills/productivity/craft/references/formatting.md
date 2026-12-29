# Craft Blocks and Markdown Quirks

How to choose a block, and what the Markdown paths do with it. The writing rules are in the parent `SKILL.md`.

## Choosing a block

- **Task:** anything to be done. Short title; detail inside the task block.
- **Toggle:** detail, history and repeated cards that most readers skip. Start with `+ Title`; child bullets need two leading spaces.
- **Nested page:** long runbooks, logs, source notes and deep reference material that would make the root page heavy.
- **Table:** comparisons, resource lists, scorecards, schedules. Markdown tables become native tables and keep inline links.
- **Callout:** the one thing to read first, a caveat or a recommendation. One per page section at most; a whole section in a callout defeats it.
- **Collection:** rows that need typed properties, state, ownership or their own detail page. Read the schema before edits.
- **Line:** a break between major groups, used sparingly.
- **Code:** a structured `type: "code"` block with `rawCode` and `language` when using the API directly.

A reference page reads best as: status or at-a-glance table, then sections, then toggles or nested pages for the detail.

Themes, fonts, covers and decorative separators are for when the user asks for a styled page. Explore the live options first (`blocks explore-themes`, `blocks explore-washi`, `blocks search-unsplash`) and read the styling back.

## Workboard task headings

Keep the task native. On an open workboard task, place one readable status label first in the heading, followed by a bold action, and one short milestone or dependency when it helps show progress. Refresh it on material change. Scheduled children appear separately in Today or Upcoming. Give each open child its own highlighted status based on the child’s progress. Keep details, owner and evidence in the first child or plan header. Keep existing tags and links in their established places. Use plain status words as well as color so the meaning survives a plain-text render.

| Label | When it is true | Light / dark highlight |
| --- | --- | --- |
| In progress | An owner is actively working on it | `#3e63dd` / `#5983ff` |
| Next | Ready but not yet started or not the current step | `#8e4ec6` / `#b07de8` |
| Needs owner | Only the user can take the next action or make the decision; use the user's preferred display name where known | `#e5484d` / `#ff6369` |
| Later | Queued but not the next action | `#8b8d98` / `#6f7180` |
| On hold | Deliberately held; no action or restart is implied | Same neutral tones as Later; keep the label distinct |

```markdown
<highlight color="#8e4ec6" colorDark="#b07de8">**Next**</highlight> **Review the export** · check the empty state
```

Use a neutral highlight for **Waiting** or **Status unverified** when a dependency or missing evidence prevents action. A completed or canceled task keeps its verified native state; never label it In progress or reopen it to change the look. Do not add a second, cosmetic checkbox, tag or clone to simulate a missing native feature.

1. Read the existing task block and its current owner/evidence. Capture the task ID, heading, checkbox state, scheduled date, deadline, repeat and completion information, as applicable. Use the existing native task and leave its placement, children, links and ownership intact.
2. For a formatting-only change, write a single heading using the structured block update with the original ID and only the heading Markdown plus any explicit style properties needed to preserve that block. Leave `taskInfo` and scheduling arguments out. On the MCP plugin use `blocks update --id <blockId> --json '{"markdown":"…"}'`; do not round-trip the read response wholesale. A native task may read back with a leading `- [ ]` or `- [x]`; do not send that marker for a heading-only change. `tasks update --markdown` can change the checkbox state. Use the established explicit state or date operation when that change is itself intended.
3. Read the same task back and confirm one correct label, the preserved heading links/markup, and unchanged task metadata and children. After creating, moving or scheduling a dated task, verify the same ID and badge in Today or Upcoming. Repair only the missing or stale badge in place. Report any unverified view. Keep a plain label if the transport cannot preserve the highlight; if it cannot safely preserve the task, leave it unchanged and report the gap. Going forward apply this on creation or substantive updates; do not churn the historical backlog just to restyle it.

## Markdown mechanics (API and plugin)

- Markdown insertion is sensitive to newline shape. Pass real newlines, not literal `\n` sequences; read back and fix escaped `\n` artifacts.
- Insert multiple list items together with real single newlines. If updating one list item into several fails, insert the replacement list after a nearby sibling, then delete the old block.
- Two leading spaces are one indentation level. Preserve indentation when editing nested lists and nested pages.
- A Markdown heading or title does not create a nested page. Create a structured page block, then resolve and read it before writing its body.
- Multi-paragraph callout Markdown creates several callout blocks.
- `***` or `---` creates a line block.
- Code fences can round-trip as inline code on some plugin paths; prefer structured code blocks.
- Craft tokens: `<page>`, `<card>`, `<pageTitle>`, `<content>`, `<callout>`, `<caption>`, `<highlight color="...">`, `==yellow highlight==`, `<comment id="...">`, `$inline math$`, `$$block math$$`, `[text](block://blockId)`, and date links in the form `date://YYYY-MM-DD`.
- Collection tags (`<collection>`, `<collectionItem>`, `<property>`, `<contentPreview>`, `<itemsPreview>`) are output-only.
- A GitHub rich preview is a `richUrl` block holding only the URL. Craft fills in its title and image afterwards, so a plain-looking read right after insertion is not a failure; read again later, or check in the app when the card matters.
- Date links (`[13 Nov](date://2026-11-13)`) link to that day's note; bold them where a date leads an entry. Tables are written as Markdown only, and the API rejects indenting one under a toggle.
- A PUT that rewrites a caption must resend the `<caption>` tags, or the block falls back to body text.
- Leave `taskInfo` out of formatting edits to a completed task: resending `state: done` resets its completion time, and sending `completedAt` alone reopens it.
- Craft rate-limits rapid writes (HTTP 429 after roughly 15 quick calls); pace bulk edits or retry with backoff.
- Inline highlights accept Craft named colors such as `yellow` and `purple`, and custom `color="#RRGGBB" colorDark="#RRGGBB"` pairs. Use a single highlight for a short status label, not the whole heading. Check the active transport's Markdown help before using gradients.

## Before handing off

- The top of the page reads at a glance without opening a toggle.
- Everything to be done is a task block, and long detail sits behind a toggle or nested page.
- Tables and links survived the readback.
