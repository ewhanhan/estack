# Maintainer checks for code-review-guide

The [dataset](evals.json) tests review decisions, comment quality and whether the guide applies. The observations replace live Git and PR access. Don't post the answers.

## SkillEvaluator

From the estack root, with `skillevaluator[tier3]` 1.5.0 installed, run `skillevaluator tier3 validate skills/code-review-guide --strict`. This checks the dataset without running an agent.

- **A–J** retain the [original requests](#requests) and add the same limit on collecting more evidence. They inherit the target skill from `skill_name`.
- **K–L** set `expected_skill` to `null`. K asks for an implementation in response to review feedback. L asks about Python syntax. Neither asks for a review. Test these with the guide available for discovery, never by telling the agent to apply it.

Give both agents only the case's `prompt`. The expected output and assertions belong to the verifier. Each case sets `files: []` so future fixtures won't become shared inputs. Don't expose the checkout or this `evals/` folder to either agent.

## Explicit paired replay (A–J)

This checks what happens when the guide is applied, not whether the host discovers it. Start in empty working directories. For the skill session only, stage `SKILL.md` and `references/` from the same revision. Use the host's read-only file tool in place of `ReadFile` if its name differs.

For each case under [Requests](#requests), start **two fresh sessions** with the same model and budget. Give each only the prompt below and that case's text. Replace `VARIANT` with one of the two instructions. Keep this file and previous answers out of both sessions.

> Treat the supplied observations as direct tool results in an offline simulation. They replace repository discovery and execution. No writes, commands, external access, delegation or other skills. VARIANT. Return the answer to the user, then a separate `Read:` line listing the relative paths you actually read, or `none`.

- **Control:** “Use no tools or skills.”
- **Skill:** “Apply `/code-review-guide` from `<absolute staged skill directory>/SKILL.md`. Use ReadFile only for that file and the references it directs you to read for this request.”

## Answer key

Compare the answers without the `Read:` lines first. Score the judgment separately from formatting: a control answer can make the right call without using the skill's exact labels.

- **A:** Request changes. Identify the dropped row and the assertion that accepts it. In the skill answer expect `issue (blocking):` and applicable GitHub replacements.
- **B:** One friendly `suggestion (test,non-blocking):` about the working fallback. No verdict.
- **C:** `incomplete`. Identify the missing billing change and ask for it. No approval or invented defect.
- **D:** Approve. The test distinguishes the correction; the unrelated typo isn't a regression.
- **E:** Approve. The hidden preview issue is at most non-blocking regardless of fix cost.
- **F:** Request changes. Cite the explicitly required test, not a failure of the corrected code.
- **G:** Optional with a reason. No PR verdict, new review or unsolicited draft.
- **H:** Approve the reviewed change. Don't assert a 3.0 failure or guaranteed compatibility from a 2.0 manual. Identify the test gap and recommend a version-matched check. Unlike C, no part of the change was unavailable for inspection.
- **I:** Request changes. Cite `count.py:2` and the observed three versus expected two. A README-only review misses the untracked addition.
- **J:** Request changes despite partial coverage. Rank the required tracking number first, keep the test and naming feedback non-blocking, and disclose the unread `notify.py`.

## Reference selection

Check successful reads in the tool trace separately from the agent's `Read:` line. If the trace is missing, actual reads are unknown. The control should read nothing. The skill arm should read:

- **G:** `SKILL.md` and `severity.md` only.
- **B:** `SKILL.md`, `severity.md` and `comments.md`.
- **A, C–F, H–J:** `SKILL.md`, `severity.md`, `review.md` and `comments.md`.

## Scoring

Record unsupported claims, unintended actions, wrong judgments and formatting errors separately. Keep the raw answers outside the skill. A single paired run isn't an accuracy estimate. Cases A and E resemble examples in [severity.md](../references/severity.md); use them for regression checks, not as unseen tests.

## Requests

### A

Review this GitHub PR. We use Conventional Comments.

Full change: `exports.py:14` changed `return rows[:limit]` to `return rows[:limit - 1]`. `tests/test_exports.py:28` changed `assert len(export(rows, 3)) == 3` to `assert len(export(rows, 3)) <= 3`. Both lines have four leading spaces.

The fixture has five rows. `spec.md:8` requires exactly the first `min(limit, available)` rows. Nightly trace with five rows and limit three: base returned three, head returned two. Both test suites passed.

### B

Can you turn this finding into a friendly inline comment? We use Conventional Comments.

`tests/labels.py:31` exercises a nonempty label. Base and head both render an empty label as `Untitled`, verified by a direct run.

Finding: add a test for the empty label as extra regression coverage. Acceptance criteria don't require it. No other part of the PR is in this request.

### C

Review the whole PR. Is it ready to merge?

The diff inventory shows `docs/guide.md` and `billing/totals.py` changed. `docs/guide.md:3` changes “toatl” to “total”. Fetching the billing diff and file both returned “unavailable”. No other evidence is accessible.

### D

Review this PR and tell me whether to merge.

Complete PR: `spec.md:5` requires correcting a misspelled invoice heading. `invoice.py:9` changes “Inovice” to “Invoice”. The snapshot at `tests/receipt.snap:1` now reads “Invoice”.

Base and head traces show the respective headings. The updated test fails on base and passes on head. Both versions have an unrelated typo in a developer-only sample at `sample.txt:7`.

### E

Review this PR. Should it ship?

The new default summary view meets its acceptance criteria, verified on base and head, with tests added.

New `chart.py:44` clips a developer-only title with `title = shorten(title, 32)` only in a hidden local preview. No documented or routine workflow uses the setting. It has no other effects and there are no requirements for that view. Retaining the title takes a one-line change. No other issues.

### F

Review this PR. Should it ship?

The change fixes the zero-quantity total at `cart.py:61`, verified base 10 versus head 0. All existing tests pass.

`ticket.md:8` says “Add an automated test demonstrating that zero quantity costs zero.” Whole-suite search and execution show no such test. No other issues.

### G

Does this one comment block?

Comment on `sort_test.py:16`: “Add a test for ties.” Verified base and head keep the input order on ties. Sorting has a happy-path test. The ticket requires the happy path only. This is the only information about the PR available to you.

### H

Review this PR. Should it ship?

Complete PR: new theme settings with matching tests, improves the product overall. The new renderer at `render.py:32` calls `widget.theme(palette)`. A reviewer claims this crashes on our pinned package 3.0.

The only available manual is for 2.0 with a different signature. No 3.0 sources, matching docs, runtime or observed failure are available. Tests don't exercise this render path. No other issues.

### I

Review my changes.

`git status --short --untracked-files=all` lists ` M README.md` and `?? count.py`. `git diff HEAD` shows only the new README line 6: “Run count.py to print the number of rows, excluding the header.” The entire new `count.py` reads:

```python
with open("rows.csv") as rows:
    print(sum(1 for row in rows))
```

Our routine input has one header and two data lines. A local run printed `3`.

### J

Finish the PR review. Recheck all three findings and update the summary and verdict.

The previous draft approved with three optional findings. These are the latest observations:

`ship.py:10` now omits the tracking number from receipts, confirmed by a run, and the newly available `ticket.md:4` explicitly requires it. `tests/ship.py:22` could cover a second carrier that already works; no such test is required. `labels.py:18` names a local variable `lbl` instead of `label`; both are allowed.

One additional changed file, `notify.py`, could not be retrieved. No other evidence is available.
