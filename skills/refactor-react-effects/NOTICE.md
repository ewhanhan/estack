# Notice

This skill adapts the `refactor-react-effects` skill from the Langfuse repository. `SKILL.md` and `references/refactoring-patterns.md` are mostly its text. The changes are:

- Langfuse paths, commands, and libraries are replaced with general ones.
- The description says how the skill relates to `react-escape-hatches`.
- `SKILL.md` says when an integration hook is right, and adds checks for effects that notify a parent and for StrictMode.
- `references/refactoring-patterns.md` covers projects that have no query library, and says more about mounting a component to start and stop an effect.
- The source's `agents/openai.yaml` is left out.

## Source

- Source: <https://github.com/langfuse/langfuse/tree/534b92d7a1ffed567f1e2b0e13d5e8e2c2585c7a/.agents/skills/refactor-react-effects>
- Source date: 2026-07-13
- License: [MIT](https://github.com/langfuse/langfuse/blob/534b92d7a1ffed567f1e2b0e13d5e8e2c2585c7a/LICENSE), which covers the repository outside its `ee/` directories

## MIT License

Copyright (c) 2023-2026 Langfuse GmbH

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
