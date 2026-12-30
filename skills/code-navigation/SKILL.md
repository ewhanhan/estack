---
name: code-navigation
description: >-
  Use to analyze code structure, find definitions and callers, trace
  execution paths, resolve imports and exports, map symbols, verify
  parser results, or assess change impact. Useful for questions like
  "How does this work?", "Where is this used?" and "What breaks if
  I change this?"
license: MIT
metadata:
  author: ewhanhan
---

# Code navigation

First-time setup: [references/installation.md](references/installation.md)

Prioritize accuracy and useful context over speed. Confirm checkout, revision or working tree, roots and languages. Respect repository rules and permissions. Navigation alone doesn't authorize writes, installs, project execution or sending source elsewhere.

## Choose evidence for the question

Read small files directly. For larger searches, keep paths, enclosing scopes, kinds, names and ranges. Filter locally before bringing results into context. Load only relevant recipes; add signatures, docs or bodies when needed, not a whole syntax tree.

- **Candidates:** `rg -l -F -- "$text" "$root"` lists files; `rg -n -F -- "$text" "$root"` adds lines. Use `-w` only where word boundaries fit. Include relevant configuration, contracts and docs.
- **Module surface:** `ast-grep outline --items exports --view signatures "$root"` shows exports. Use `--items structure --view names` for local declarations. Directory and file defaults differ.
- **Syntactic roles:** [Structural recipes](references/ast-grep-recipes.md) cover declarations, decorators, calls and import/export specifiers. Use `ast-grep run` for nodes, `scan` for relationships. Consult `/ast-grep` if available for advanced rules.
- **Inside one file:** [Single-file recipes](references/ts-pack-recipes.md) use `ts-pack process` for nested ownership, signatures, ranges and diagnostics. Reserve `parse` for grammar shape. Verify syntax with the language parser, even when Tree-sitter reports no errors.
- **Symbol identity:** Even an exact call match can name a different binding. Use the configured language service (such as an `LSP` tool, loaded first if deferred) or compiler for references, aliases, overloads, overrides and inferred types. Otherwise trace bindings manually and flag unresolved uses. Separate direct calls from callbacks, types from runtime values, and production from generated copies, tests and fakes.

For shell recipes use quoted absolute or `./` paths, `set -o pipefail` in Bash/Zsh, and check stderr and producer status.

## Verify and report

Read decisive source ranges, including adjacent docs, modifiers, guards and cleanup. Expand to the enclosing scope if needed. Follow re-exports, injection, configuration and relevant error or async paths. For routes, connect decorators to prefixes, mount sites and downstream calls. Stop when the evidence answers the question.

For inventories, absence claims or conflicting evidence, apply [coverage and failure checks](references/extraction-limitations.md). A failed search isn't an empty result.

Lead with the answer. Cite decisive paths and one-based locations per host conventions. Distinguish text hits, syntax, resolved bindings and observed behavior. State scope, exclusions and material uncertainty, especially for “all” or “none”.
