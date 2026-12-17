# Single-file evidence with ts-pack

Set `file` to one source path or use `-` with explicit `-l` for stdin. `name` is a literal identifier. `ts-pack info` reports known and downloaded status, not offline availability. Some builds bundle grammars. Avoid unapproved downloads.

`process` defaults to structure, imports and exports. `--features` **replaces** those defaults. Combine needed fields in one invocation; `--all` adds extractors without improving existing ones. Empty arrays may be absent. `[]?` handles this but can't distinguish an empty result from an unrequested field.

## Nested definitions

Recurse through children, retaining anonymous containers in owner paths. This finds methods and functions inside factories. Check decorators separately.

```bash
ts-pack process "$file" --features structure,diagnostics |
jq -r '
  def defs($path):
    ($path + [(.name // "<anonymous@\(.span.start_line+1):\(.span.start_column+1)>")]) as $here
    | (if .name then "\(.span.start_line+1)-\(.span.end_line+1) \(.kind) \($here|join("."))" else empty end),
      (.children[]? | defs($here));
  "parse errors: \(.metrics.error_count)", (.structure[]? | defs([]))'
```

## TS / TSX module candidates

Combine structure (including arrows) with symbols (including constants and type aliases). Deduplicate identical names and byte spans, then suppress contained entries for an outer view.

```bash
ts-pack process "$file" --features structure,symbols,diagnostics |
jq -r '
  "parse errors: \(.metrics.error_count)",
  ([.structure[]?, .symbols[]?] | map(select(.name))
   | unique_by([.span.start_byte, .span.end_byte, .name])
   | . as $items | .[] as $i
   | select(any($items[]; .span.start_byte < $i.span.start_byte and .span.end_byte >= $i.span.end_byte) | not)
   | $i | "\(.span.start_line+1)-\(.span.end_line+1) \(.kind) \(.name)")'
```

Containment approximates scope. Unknown owners can leave callbacks looking top-level. Arrow spans can start below the binding. Verify mutable and destructured bindings with declaration nodes or the compiler. Skip containment filtering when nested definitions matter.

## Specific definition

Keep every matching name, then disambiguate by owner. Signatures can span lines or omit an arrow's binding. If structure omits the declaration, check symbols and source before concluding it's missing.

```bash
ts-pack process "$file" --features structure,diagnostics |
jq -r --arg name "$name" '
  "parse errors: \(.metrics.error_count)",
  (.structure[]? | recurse(.children[]?) | select(.name == $name)
   | "\(.span.start_line+1)-\(.span.end_line+1) \(.name) \(.signature // .kind)")'
```

## Dependencies and documentation

Keep full imports. Read original export clauses at the reported ranges. Check Python future imports and `__all__` separately.

```bash
ts-pack process "$file" --features imports,exports,diagnostics |
jq -r '
  "parse errors: \(.metrics.error_count)",
  (.imports[]? | "\(.span.start_line+1) \(.source)"),
  (.exports[]? | "\(.span.start_line+1)-\(.span.end_line+1) \(.kind) \(.name)")'
```

For documented contracts, check `docstrings` and `comments` against owner and behavior. Missing `.doc_comment` doesn't rule out documentation.

```bash
ts-pack process "$file" --features docstrings |
jq -r '.docstrings[]? | "\(.span.start_line+1) \(.text)"'
```

## Parse checks

Check errors even on successful exit:

```bash
ts-pack process "$file" --features diagnostics |
jq '{errors:.metrics.error_count, diagnostics:[.diagnostics[]? |
  {message, line:(.span.start_line+1), column:(.span.start_column+1)}]}'
```

For a grammar-level flag only:

```bash
ts-pack parse "$file" --format json | jq '{language,has_errors}'
```

`.sexp` shows nodes without identifier or literal text. Different endpoints can yield identical trees. Debug with a minimal snippet. Clean parsing proves neither type nor runtime correctness.

Prefer exact source ranges. If the relevant span is unknown and the file must be read incrementally, `--chunk-size "$bytes"` separately adds `.chunks[]?` with `start_line`, `end_line` and `content`. Filter locally and check neighboring chunks: bytes aren't tokens, and definitions may be split.

Sources: [CLI](https://github.com/xberg-io/tree-sitter-language-pack/blob/v2.2.0/crates/ts-pack-cli/src/main.rs), [feature selection](https://github.com/xberg-io/tree-sitter-language-pack/blob/v2.2.0/crates/ts-pack-core/src/process_config.rs), [extraction logic](https://github.com/xberg-io/tree-sitter-language-pack/blob/v2.2.0/crates/ts-pack-core/src/intel/intelligence.rs).
