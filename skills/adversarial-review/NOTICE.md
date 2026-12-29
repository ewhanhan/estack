# Notice

This skill adapts the `adversarial-review` prompt from OpenAI's Codex plugin for Claude Code. `SKILL.md` is mostly its text. The changes are:

- The prompt is a skill, with new frontmatter.
- The section that gives Codex its role, the user focus line, and the template's placeholders for repository context are removed. `$ARGUMENTS` names the target.
- The review is written as a verdict and a list of findings instead of JSON.
- The reviewer reads the code with its own tools, and cites the line range it read.
- This `NOTICE.md` is new.

`LICENSE.txt` is an unchanged copy.

- Source: <https://github.com/openai/codex-plugin-cc/blob/bc8fa661a50998ead1c1164a94339fc9cab1d742/plugins/codex/prompts/adversarial-review.md>
- Source date: 2026-04-08
- License: [Apache License 2.0](LICENSE.txt)

## Source's NOTICE

Copyright 2026 OpenAI

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
