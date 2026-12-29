# Notice

This skill adapts the `cli-creator` skill from OpenAI's skills repository. The changes are:

- `SKILL.md` has new `license` and `metadata` fields in its frontmatter.
- `SKILL.md` and `references/agent-cli-patterns.md` address any coding agent instead of Codex, and the companion skill step no longer names Codex's skills folders. Apart from the TypeScript/Node change below, the rest of their text is the source's.
- The TypeScript/Node section of `SKILL.md` starts a new project from the estack author's Vite+ template, and installs with `pnpm add --global .` because pnpm 12 has no `pnpm link --global`.
- The source's `agents/openai.yaml` is left out.
- This `NOTICE.md` is new.

`LICENSE.txt` is an unchanged copy.

- Source: <https://github.com/openai/skills/tree/0ed2046f287a92b5f4bcace213dcb3cc5f094cb9/skills/.curated/cli-creator>
- Source date: 2026-04-10
- Creator: OpenAI. The source has no copyright line and no NOTICE file.
- License: [Apache License 2.0](LICENSE.txt)
