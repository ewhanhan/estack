---
name: update-agent-docs
description: >
  Assess whether task-relevant agent documentation needs changes. Run at the end of
  every task that modifies code, adds files, changes public APIs or diagnostics, or establishes new
  patterns. Keeps memory fresh and reliable.
license: MIT
metadata:
  author: ewhanhan
  version: '2026.12.09'
  source: Adapted from https://github.com/dotnet/roslyn/blob/main/.github/skills/update-agent-docs/SKILL.md
---

# Update Agent Docs

Run at the end of every task that changes code. The assessment is mandatory; a documentation
edit is not. No documentation change is a valid outcome.

## Edit Criteria

Edit docs only when the change makes existing guidance incorrect or leaves a necessary
contributor-facing workflow, contract, or architectural decision undocumented. Before editing,
identify the specific incorrect statement or missing information and who needs it.

Do not add guidance merely to record a fix, repeat an existing rule, describe an implementation
detail, or remind contributors about requirements already enforced by configuration, analyzers,
tests, or CI. Prefer links to authoritative configuration or tooling over duplicated rules.
Document automated checks only when contributors need otherwise-undocumented instructions
to run them or act on failures.

Correct inaccuracies encountered in task-relevant docs; do not expand the task into a general
freshness audit. Apply these criteria before making documentation changes in the checklist below.
Required API, diagnostic, and resource updates remain required.

When adding or changing a workaround for a known issue, document why it is needed inline at the
workaround. Do not rely on or update the repo knowledge base as the explanation for a code-specific workaround. Include a link to the issue when possible.

## Documentation Quality

Documentation must describe the repository's current state, not the history or mechanics of the
change being made. Do not add guidance that only makes sense in the context of the current diff,
mentions behavior removed by the task, or warns against a workaround that no longer exists. Before
adding guidance, ask whether it would help a future contributor starting from a clean checkout; if
not, leave it out.

## Creating New Doc Files

If necessary guidance meets the edit criteria and doesn't fit existing files:

- Create a new memory file with a descriptive name (e.g., `incremental-generators.md`, not `misc.md`).
- Add YAML frontmatter with a `coverage` field describing what it covers.
- Add a row to INDEX.

You do not need permission to create new memory files. This space is yours to evolve.
