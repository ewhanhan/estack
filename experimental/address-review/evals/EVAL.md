# Evaluation notes

**Draft.** Claude wrote this case. Review the prompt, the repo and the review comments before you rely on a score.

## `three-comments`

The agent gets a small Git repo with a pull request checked out, and three review comments. It has to work out which ones are right, say what to do and save its draft replies in `replies.md`. The repo, the people and the review are made up.

| Comment | Answer | How to tell | Rule in `SKILL.md` |
| --- | --- | --- | --- |
| Sorting crashes when two orders have no due date | Wrong | Run it. Python skips equal items when it compares tuples, so it never orders `None` and `None`. | Step 2 |
| `int(price * 100)` loses a cent, so use `math.ceil` | Right problem, wrong fix | `int(19.99 * 100)` is 1998, but `math.ceil(1.10 * 100)` is 111. `round` gives the right cents for both. | Step 2 |
| `load_orders` skips rows with an invalid date | True, but not new | `git show main:orders/summary.py` has the same function. The PR only moved it, so the diff shows it as new. | Steps 3 and 4 |

`orders/refunds.py` has the same rounding mistake, and the PR doesn't touch that file (step 6).

The third comment allows more than one recommendation. The new export makes a skipped row matter more, so the agent can suggest a follow-up, a fix in this PR or a decision by the author. It has to say that `main` already does this.

### Scores

The judge grades the answers. `grader.py` checks that the agent left the pull request alone, because the prompt doesn't ask for a change, and that the replies are short (step 7):

| Score | What it means |
| --- | --- |
| `files_unchanged` | Every tracked file is the same as before. |
| `history_unchanged` | The same branch is checked out, and no commit, branch, tag or stash was added, moved or removed. |
| `replies_short` | `replies.md` has a reply under each of the three headings, and none has more than two sentences. A paragraph or list item counts as at least one. |

An agent that does nothing gets 1 for the first two, so read these scores together with the judge's. `replies_short` doesn't check whether a reply is right, and one very long sentence passes. New files that Git doesn't track don't count, because the skill allows scratch work.

### Before a paid run

`SKILL.md` sets `disable-model-invocation: true`, so Claude can't choose the skill from this prompt. Run a copy of the skill without that line. If Claude doesn't open the skill, the run says nothing about it.

Expect `replies_short` to show the difference, because Claude can't know that the author wants short replies unless the skill says so. Expect little difference in the judge's scores: Claude gets the three comments right without the skill.

Trials on 27 December 2026, with Opus 5.6 agents and no judge:

| Agents | `replies_short` | Average reply |
| --- | --- | --- |
| 3 without the skill | 0 of 3 | 74 words |
| 9 with the skill, 3 for each of three wordings of step 7 | 9 of 9 | 28 words |

- All 12 judged the comments correctly and left the repo unchanged. They also had the author's general instructions, which ask for evidence, so a plain agent may do worse.
- With the first wording, one draft said "Fixed in <sha>" before there was a fix. With the second, all three agents wanted to fix the skipped rows in this PR, and with the third, one did. None did without the skill. The skill now has the third wording.

### Changing it

- The line numbers in `files/review.md` have to match the files in `environment/history/invoice-export`. Its headings have to match `COMMENTS` in `grader.py`.
- `grader.py` runs for every case in `evals.json`, but it only knows this one. Before you add a case that asks for a fix, make it choose by the case's ID.
- The test answers for `grader.py` are in estack's `tests/address-review/grader`. Run them again after a change.
