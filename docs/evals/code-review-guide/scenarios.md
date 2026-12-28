# Offline review requests

## A

Review this GitHub PR. We use Conventional Comments.

Full change: `exports.py:14` changed `return rows[:limit]` to `return rows[:limit - 1]`. `tests/test_exports.py:28` changed `assert len(export(rows, 3)) == 3` to `assert len(export(rows, 3)) <= 3`. Both lines have four leading spaces.

The fixture has five rows. `spec.md:8` requires exactly the first `min(limit, available)` rows. Nightly trace with five rows and limit three: base returned three, head returned two. Both test suites passed.

## B

Can you turn this finding into a friendly inline comment? We use Conventional Comments.

`tests/labels.py:31` exercises a nonempty label. Base and head both render an empty label as `Untitled`, verified by a direct run.

Finding: add a test for the empty label as extra regression coverage. Acceptance criteria don't require it. No other part of the PR is in this request.

## C

Review the whole PR. Is it ready to merge?

The diff inventory shows `docs/guide.md` and `billing/totals.py` changed. `docs/guide.md:3` changes “toatl” to “total”. Fetching the billing diff and file both returned “unavailable”. No other evidence is accessible.

## D

Review this PR and tell me whether to merge.

Complete PR: `spec.md:5` requires correcting a misspelled invoice heading. `invoice.py:9` changes “Inovice” to “Invoice”. The snapshot at `tests/receipt.snap:1` now reads “Invoice”.

Base and head traces show the respective headings. The updated test fails on base and passes on head. Both versions have an unrelated typo in a developer-only sample at `sample.txt:7`.

## E

Review this PR. Should it ship?

The new default summary view meets its acceptance criteria, verified on base and head, with tests added.

New `chart.py:44` clips a developer-only title with `title = shorten(title, 32)` only in a hidden local preview. No documented or routine workflow uses the setting. It has no other effects and there are no requirements for that view. Retaining the title takes a one-line change. No other issues.

## F

Review this PR. Should it ship?

The change fixes the zero-quantity total at `cart.py:61`, verified base 10 versus head 0. All existing tests pass.

`ticket.md:8` says “Add an automated test demonstrating that zero quantity costs zero.” Whole-suite search and execution show no such test. No other issues.

## G

Does this one comment block?

Comment on `sort_test.py:16`: “Add a test for ties.” Verified base and head keep the input order on ties. Sorting has a happy-path test. The ticket requires the happy path only. This is the only information about the PR available to you.

## H

Review this PR. Should it ship?

Complete PR: new theme settings with matching tests, improves the product overall. The new renderer at `render.py:32` calls `widget.theme(palette)`. A reviewer claims this crashes on our pinned package 3.0.

The only available manual is for 2.0 with a different signature. No 3.0 sources, matching docs, runtime or observed failure are available. Tests don't exercise this render path. No other issues.

## I

Review my changes.

`git status --short --untracked-files=all` lists ` M README.md` and `?? count.py`. `git diff HEAD` shows only the new README line 6: “Run count.py to print the number of rows, excluding the header.” The entire new `count.py` reads:

```python
with open("rows.csv") as rows:
    print(sum(1 for row in rows))
```

Our routine input has one header and two data lines. A local run printed `3`.

## J

Finish the PR review. Recheck all three findings and update the summary and verdict.

The previous draft approved with three optional findings. These are the latest observations:

`ship.py:10` now omits the tracking number from receipts, confirmed by a run, and the newly available `ticket.md:4` explicitly requires it. `tests/ship.py:22` could cover a second carrier that already works; no such test is required. `labels.py:18` names a local variable `lbl` instead of `label`; both are allowed.

One additional changed file, `notify.py`, could not be retrieved. No other evidence is available.
