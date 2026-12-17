# Structural search

Set `root` (directory), `file` (source path), `name` (literal identifier) and `lang` (`ts` or `tsx`) as needed. `run` can exit 1 on no matches. `jq` can also filter a successful query to zero rows.

## Map a module

Choose `--items structure`, `imports`, `exports` or `all`. Views: `names` groups names, `signatures` shows one line per item, `digest` summarizes members and `expanded` lists direct members. `--pub-members` filters members only. Signatures may show only the first line.

```bash
ast-grep outline --items structure --view names "$root"
ast-grep outline --items exports --view signatures "$file"
ast-grep outline --items imports --view names "$file"
ast-grep outline --items structure --view expanded "$file"
```

`--match` tests top-level names and signature text, not members. Compare `.name` for exact matches. Omit `select` for an inventory; grouped text can hide duplicate imports.

```bash
ast-grep outline --items structure --view names --json=stream "$file" |
jq -r --arg name "$name" '
  .path as $p | .items[]? | select(.name == $name) |
  "\($p):\(.range.start.line+1)-\(.range.end.line+1) \(.symbolType) \(.name)"'
```

Outline streams contain files (`.path`, `.items`); `run` and `scan` stream matches (`.file`, `.text`, `.range`). `--json=compact` returns an array instead. Project matches to locations before returning long bodies or secondary matches.

## Python

Include nested functions and methods. Decorators fall outside `function_definition` ranges. Inspect `decorated_definition` for ownership, stacking and multiline arguments. Check registration before claiming a route is mounted.

```bash
ast-grep run -l python -k 'function_definition, class_definition, decorator' --json=stream "$file" |
jq -r '"\(.file):\(.range.start.line+1)-\(.range.end.line+1) \(.text|split("\n")[0])"'
```

Include future statements, aliases and relative dots:

```bash
ast-grep run -l python -k 'import_statement, import_from_statement, future_import_statement' --json=stream "$file" |
jq -r '"\(.file):\(.range.start.line+1) \(.text)"'
```

## TypeScript and TSX

Cover both grammars: repeat with `lang=ts` and `lang=tsx`, or verify path inference for shared kinds. Prefer `function_declaration`: a bodyless pattern can match overload signatures, and even `function $F($$$) { $$$ }` can miss generics and typed returns.

```bash
ast-grep run -l "$lang" -k 'function_declaration, class_declaration, interface_declaration, type_alias_declaration, enum_declaration, variable_declarator, method_definition' --json=stream "$file" |
jq -r '"\(.file):\(.range.start.line+1)-\(.range.end.line+1) \(.text|split("\n")[0])"'
```

These matches span all depths. Separate locals from module scope. Check overloads, anonymous defaults, generators and ambient declarations separately.

For array bindings and renamed properties missed by outlines, inspect the binding side. Use the compiler for complete inventories, including defaults, rest and nested patterns.

```bash
ast-grep run -l "$lang" -k 'variable_declarator > array_pattern > identifier, variable_declarator > object_pattern > pair_pattern > identifier' --json=stream "$file" |
jq -r '"\(.file):\(.range.start.line+1) \(.text)"'
```

Read export clauses for public names. Follow star exports. `import()` and `require()` are calls.

```bash
ast-grep run -l "$lang" -k 'import_statement, export_statement' --json=stream "$file" |
jq -r '"\(.file):\(.range.start.line+1)-\(.range.end.line+1) \(.text|split("\n")[0])"'
```

For aliases and multiline specifiers:

```bash
ast-grep run -l "$lang" -k 'import_specifier, export_specifier' --json=stream "$file" |
jq -r '"\(.file):\(.range.start.line+1) \(.text)"'
```

For ordinary identifier calls, require an `arguments` child to exclude tagged templates. Match the local alias. This handles comments between callee and arguments, generics and optional calls.

```bash
ast-grep run -l "$lang" -k 'call_expression:has(> arguments) > identifier' --json=stream "$root" |
jq -r --arg name "$name" 'select(.text == $name) |
  "\(.file):\(.range.start.line+1):\(.range.start.column+1) \(.text)"'
```

For namespaces, members and parenthesized callees, inspect the receiver. A property name alone can't distinguish `module.send()` from an unrelated `logger.send()`:

```bash
ast-grep run -l "$lang" -k 'call_expression:has(> arguments) > member_expression, call_expression:has(> arguments) > parenthesized_expression' --json=stream "$file" |
jq -r '"\(.file):\(.range.start.line+1) \(.text|split("\n")[0])"'
```

Check shadowing. Computed access, JSX tags, callbacks and indirect calls need separate queries. For direct callees use `has` with `field: function` and default child depth. `stopBy: end` can count the outer call in `load().then(cb)`. Use deep searches deliberately, respecting scope boundaries.

## Unexpected results

Check file discovery separately. Test a positive and a near-miss with `--stdin`. Inspect patterns with `--debug-query=sexp` and explicit `-l`; test relationships with `scan --inline-rules`.

Sources: [outline modes](https://github.com/ast-grep/ast-grep/blob/0.51.4/crates/cli/src/outline.rs), [bundled TS rules](https://github.com/ast-grep/ast-grep/blob/0.51.4/crates/outline/src/default_rules/typescript.yml), [relational rules](https://ast-grep.github.io/guide/rule-config/relational-rule.html).
