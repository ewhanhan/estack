# Notice

This skill adapts the `composition-patterns` skill by Vercel Engineering. All eight rules are included. The changes are:

- Examples use web elements instead of React Native ones.
- Compound components are exported with `Object.assign`, with a note about Server Components.
- `state-context-interface` adds a stable-store version for state that changes often.
- `state-lift-state` says to lift state only when something outside needs it.
- `react19-no-forwardref` no longer calls `useContext` incorrect.
- Undefined names in two examples are fixed.
- `SKILL.md` is edited for this skill.

## Source

- Source: <https://github.com/vercel-labs/agent-skills/tree/main/skills/composition-patterns>
- Adapted from commit: `18e8440f8e9eebe072fe1617bf19af957e942a97`
- Creator: Vercel Engineering
- License: MIT, as the source skill's frontmatter and the repository's README state. The repository has no LICENSE file, so there is no copyright line to reproduce.

## MIT License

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
