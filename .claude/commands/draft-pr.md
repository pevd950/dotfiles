---
argument-hint: "[title]"
description: Open or reuse a draft pull request for the requested changes.
---

Use the repository’s branch conventions and actual default branch unless the user specifies a base. Inspect the working tree, staged changes and branch diff. Keep the PR scoped to the requested changes. Isolate unrelated commits and preserve unrelated work, including staged edits.

If there’s no scoped diff, report that. Otherwise push the scoped branch. Reuse an existing PR for the same head and base, preserving its review state, or create one with `gh pr create --draft`. Use $ARGUMENTS as the title when supplied. Summarize the change, actual checks and any migration steps.

Return the PR link. For authorized delivery beyond the draft, follow the babysit-pr skill.
