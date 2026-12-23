# Notice

This skill adapts the `react-best-practices` skill by Vercel Engineering. Of the 74 files in `rules/`, 41 are the source's rule files unchanged, 30 are the source's files edited, and 3 are added. `SKILL.md` is edited for this skill. The source's `server-after-nonblocking` rule is left out because it applies only to Next.js.

The edits remove Next.js and Vercel specifics, correct examples and claims that were wrong or out of date, and add newer React APIs. Some corrections follow proposals in the source repository's pull requests 70, 138, 141, 180, 345, 378, and 380.

The added rules also adapt Vercel Engineering's work from the same repository:

- `js-hoist-intl` comes from the `react-native-skills` skill.
- `rerender-lower-context-providers` comes from pull request 276, with a corrected example.
- `client-revoke-blob-urls` comes from pull request 326, with a longer delay before revoking.

- Source: <https://github.com/vercel-labs/agent-skills/tree/main/skills/react-best-practices>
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
