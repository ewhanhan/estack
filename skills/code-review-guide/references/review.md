# Review a change

## Establish scope

Use the requested PR, diff, commit, paths or staged changes. Identify the base and head before attributing a problem to the change. For a PR, check its description and acceptance criteria.

Don't substitute local edits for a remote diff or extend a verdict beyond the requested scope.

If no target was given, review the working tree against `HEAD`:

1. Run `git status --short --untracked-files=all` to list tracked changes and individual new files.
2. Read `git diff HEAD` for the combined staged and unstaged changes to tracked files.
3. Read the contents of each `??` file separately as an addition. The diff omits them.

If there's no change to review, say so and ask for the target. Don't approve an empty comparison.

## Inspect the change

**Start with the design.** If a fundamental flaw requires a redesign, lead with that blocker, say where you stopped and skip line edits that the redesign will invalidate.

Otherwise, read every requested line in context, following callers and tests where needed. If a decision depends on unclear intent, ask a focused question and state what remains unreviewed.

Use these checks to find consequential issues, not as required headings in the response:

- **Design:** Do the parts interact correctly? Does this responsibility belong here, in a shared library, or outside the current change?
- **Functionality:** Compare intended and observed behavior, including user-facing flows, boundary inputs, failures, races and deadlocks.
- **Complexity:** Can the next reader follow the code? Look for abstractions that solve hypothetical needs and for added complexity that obscures the actual behavior.
- **Tests:** Would the tests fail on the broken behavior? Expect appropriate unit, integration or end-to-end coverage alongside logic changes and protection for refactors. Check the assertions, not just a green run.
- **Naming and comments:** Do names communicate intent? Prefer clear code for the mechanics and comments for non-obvious reasons.
- **Style and consistency:** Check the project guide. Separate broad formatting churn from functional edits.
- **Documentation:** Check READMEs and generated references when build, test, usage or release instructions change.
- **Change hygiene:** Flag unrelated refactoring mixed with features or fixes. If the scope prevents a reliable review, suggest smaller changes that build on each other.

## Report the result

Open with **Verdict: `…`** and one sentence explaining the decision. Choose in order:

1. `needs-changes` — at least one finding is Blocking. If coverage is partial, also say what remains unchecked. A known blocker still prevents merging.
2. `incomplete` — no confirmed blocker, but part of the requested change couldn't be inspected or understood. Name the gap and the smallest input needed to finish.
3. `approve` — reviewed the requested scope in context and found no blocker. If there are no material findings, say so plainly.

**Distinguish missing review coverage from an unverified allegation.** If you reviewed the whole change, report the uncertainty and how to check it. A claim you couldn't substantiate doesn't by itself make the review incomplete.

For **three or more findings**, follow the verdict with a ranked summary: one line per finding stating what must change before merge or can wait, and why. Group the paste-ready comments by severity, Blocking first. Close with specific praise only when warranted.

Before returning, check that the verdict, summary and labels still agree after any relabeling.
