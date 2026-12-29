# Notice

This skill adapts the `frontend-large-feature-architecture` skill from the Langfuse repository. `SKILL.md` and the files in `references/` are mostly its text. The changes are:

- Langfuse paths, features, and libraries are replaced with general ones, and any external store can hold feature state, not only Zustand.
- The description says how the skill relates to `refactor-react-effects`.
- `SKILL.md` says when to memoize.
- `references/controller-migration.md` lists first steps by kind of screen instead of by Langfuse feature.
- The source's `references/virtualized-lists.md` and `agents/openai.yaml` are left out.

## Source

- Source: <https://github.com/langfuse/langfuse/tree/534b92d7a1ffed567f1e2b0e13d5e8e2c2585c7a/.agents/skills/frontend-large-feature-architecture>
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
