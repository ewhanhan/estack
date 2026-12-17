# Coverage and failure checks

## Before saying “all”, “only” or “none”

1. Define the unit: files, declarations, bindings, public exports, references or runtime calls. Decide whether to include nested, type-only, generated, vendored and test sources.
2. Compare `rg --files "$root"` with the expected checkout, tracked manifest, untracked changes, extensions, symlinks and ignore rules. A tool can only report files it discovered. Don't bypass exclusions indiscriminately or expose credentials or governed data.
3. Separate no matches from invalid patterns, missing tools, unsupported grammars, absent fields, parse recovery and partial output. `rg` normally returns 1 for no match, 2 for errors. Check warnings even on success. Verify versions and help if flags or fields differ. If grammar availability is uncertain, read source instead of risking a download.
4. Cross-check names **and locations** independently. Two views of one syntax tree can share omissions. Reconcile differences against source, including aliases and owners. Test a positive, a different shape and a near-match. Process long results by group or label a sample; never silently truncate.

## Independent checks without running the target

Use trusted parsing tools, without importing project modules or invoking builds and tests. Report which checks actually ran.

- **Python:** `ast.parse` the source. Track owners through classes, `FunctionDef` and `AsyncFunctionDef`. Compare one-based `lineno` through `end_lineno`, `decorator_list`, `Import` and `ImportFrom`. Parsing doesn't resolve imports or perform every compiler check.
- **TypeScript:** Walk source `statements` for module scope. Recurse through binding patterns, not property keys. Confirm project configuration, module resolution and index coverage. Resolve import aliases and compare checker symbols at use and declaration. Separate syntactic from semantic diagnostics. Label manual traces when compiler evidence is unavailable.

## Observed gaps: Python, TS and TSX

Recheck on other versions or grammars.

- **rg:** Comments and strings can match. Renames and multiline syntax can hide references. Look for route prefixes and registration alongside relative paths.
- **ast-grep 0.51.4:** Top-level outlines may label TS aliases `struct`, group or omit destructured names, and skip nested declarations. Check declaration nodes and Python decorators directly.
- **ts-pack 2.2.0:** Structure can omit TS type aliases, decorators and anonymous constructs. Traverse unnamed TSX containers without counting them as declarations. Symbols represent recognized declarations, not references, and can miss arrows, `let` and destructuring. Exports may use local names or group several bindings. Python future imports and `__all__` can be absent even with `--all`.
- **Syntax:** Tree-sitter may miss invalid arguments, indentation and mismatched JSX closing tags. Validate with the language parser or compiler.
- **Reachability:** Registration, wrappers, configuration and dynamic dispatch can change behavior. Mark unresolved calls and possible consumers. A definition or a test alone doesn't establish what ran in a particular environment.

## Ranges

Display zero-based JSON lines as one-based. End positions are exclusive. If an end position is on a later line at column zero, exclude that line from the inclusive range. Recipes assume declarations end within a line. Byte offsets, Unicode characters and UTF-16 positions differ; preserve encoding when slicing.

Look above spans for docs, decorators, exports, variable bindings and overloads; below for registration and cleanup. Keep definition, registration, use and validation locations distinct.
