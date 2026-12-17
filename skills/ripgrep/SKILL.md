---
name: ripgrep
description: >-
  INVOKE THIS SKILL when searching local file contents, locating files
  by name, counting text occurrences, or investigating missing search
  results. Covers ripgrep (rg), literal and regex matching, file
  filtering, ignore rules, multiline searches, and output verification.
compatibility: Requires ripgrep (rg). PCRE2 support is optional.
license: MIT
metadata:
  author: ewhanhan
  version: '2026.12.17'
  source: Based on https://github.com/BurntSushi/ripgrep/blob/16.0.0/GUIDE.md
  attribution: Inspired by the ripgrep skill by jpcaparas at https://github.com/jpcaparas/skills/blob/main/skills/engineering/ripgrep/SKILL.md
---

# Ripgrep

Use `rg` for local text or paths. Read a known file for a full summary, use ast-grep for syntax and language services for symbol references. In IDE search, use only supported parameters; escape literals when only regex is available.

Search the narrowest sufficient root. For reproducible counts and coverage, bypass personal config on each command with `--no-config`; ignore rules still apply.

```bash
rg --no-config -H -n -F -s -e '--dry-run?' -- src/
rg --no-config --files src/
```

Pass each option separately in argument arrays. `-I` suppresses filenames; `-h` prints help, unlike grep. `-N` suppresses line numbers. `-H -n` keeps path and line, `-F` matches literal substrings, `-s` fixes case. Add `-w` for word boundaries (not symbol identity) or `-x` only for whole lines. Keep the entire literal after `-e`, including any leading dash and trailing punctuation. Quote it in the shell. Repeat `-e` for alternatives. Use `-l -0` for machine-readable matching paths. `-c` counts matching lines by default; `--count-matches` counts occurrences per file.

Before reporting no matches, verify the root, filters, skipped files, spelling, casing, multiline possibilities, truncation and errors. Inspect representative hits. Report only what was searched; text search cannot rule out aliases or external callers. Exit 1 means no match, 2 an error. `-q` can return 0 on a match despite errors. Inspect stderr and each pipeline stage's status.

## Path selection

Recursive searches normally skip hidden, ignored and binary paths and don't follow links. Inspect candidates with `rg --no-config --debug --files src/`. Pass a known file directly to bypass ignore and glob filters.

`-t ts` respects Git ignores but can include matching dotfiles, not children of skipped hidden directories. For visible files, add `-g '!.*'`. Positive `-g` globs can override ignores; later matching globs win. Quote globs; check extensions with `--type-list`.

`.rgignore` outranks `.ignore`, then `.gitignore`. Outside a repo, use `--no-require-git` to apply Git rules. Widen only as needed: `--hidden` and `--no-ignore` are independent. For all text files within a specified root, use both (`-uu`) to include hidden and ignored paths. Keep defaults for normally searchable files. `--include-zero` does not widen scope. `-uuu` adds binary searching to both but does not follow links (`-L`) or treat binary as text (`-a`, beware terminal controls).

Preserve NUL records through the pipeline:

```bash
rg --no-config --files -0 . | rg --no-config --null-data -s -e '(^|/)Dockerfile$'
```

## Patterns and output

`-U` permits multiline matching but `.` still excludes newlines. Use `-U -o '(?s)start.*?end'` for separate spans. Backreferences and lookaround need `-P`; check `rg --pcre2-version`.

`-co` counts occurrences. `-Uc` counts occurrences only when the pattern can span lines; a plain literal still counts lines. `--include-zero` keeps zeroes. `-m` limits matching lines per file. `--sort path` forces single-threaded output.

Use `--json` without other output modes. In rg 16 the last mode wins silently: `--json -c` gives plain counts; `-c --json` gives JSON events. One match event may have many submatches. Read `data.stats.matches` on end events per file or the summary for a total. `-r` changes output, never files.

`RIPGREP_CONFIG_PATH` points to a config file: one argument per line, `#` comments. Check the installed `rg --help` when uncertain.
