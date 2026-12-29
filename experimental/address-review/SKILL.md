---
name: address-review
description: Assesses review feedback on your own pull request, verifies each claim, and drafts fixes and replies. Use when a reviewer requests changes or comments on a PR you wrote.
disable-model-invocation: true
license: MIT
metadata:
  author: ewhanhan
  internal: "true"
---

# Address review feedback

Work as the PR's author. Read the project's review policy first, such as `REVIEW.md`.

Investigate, run tests and draft freely. Edit the PR's code, commit, push, post, resolve threads or change tickets only when the user asks for that action. Rewriting a pushed branch needs its own yes.

1. Read inline threads, review summaries (approvals too) and PR comments. One comment can hold several findings; handle each separately. If you can't tell what the reviewer is asking for, draft a question.
2. Judge the problem, its stated cause and the suggested fix separately. Reproduce a claim about behavior, or trace it in the code, before you accept or reject it.
3. Check whether the problem exists without this PR, and whether it still holds on the current head and base. In a stack, find the PR that introduced it.
4. Mark each finding new, base changed, pre-existing, harmless, invalid or pending. If the PR makes an old problem easier to hit, say so. For pending, say what would settle it. Questions and preferences need an answer, not a label.
5. Recommend one next step: fix, answer, follow-up or user decision. Look for an existing ticket before suggesting a follow-up. Leave product, compatibility and release decisions to the user.
6. For a fix, look for the same mistake in related code, not just the diff. If the code confused the reviewer, prefer clearer code to a longer reply. If an experiment can settle which fix is better, try the options in scratch space.
7. Draft each reply for the place the feedback was given. Keep each reply to one sentence: the answer, the reason for declining, or the fix. Add a second only if the reviewer's question needs it or your fix differs from their suggestion. Give the evidence to the user, not the reviewer. Check every fact in your reply as carefully as the reviewer's claim. Don't call something fixed until the fix is pushed; then `Fixed in <sha>.` is enough. Check that the PR description still matches.

If the PR changes while you work, recheck the findings it affects.

For Azure DevOps, read [the adapter](references/azure-devops.md).
