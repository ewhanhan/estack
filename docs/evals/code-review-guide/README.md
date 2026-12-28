# Maintainer checks for code-review-guide

The [dataset](../../../skills/code-review-guide/evals/evals.json) tests review decisions, comment quality and whether the guide applies. The observations replace live Git and PR access. Don't post the answers.

## SkillEvaluator

From the estack root, with `skillevaluator[tier3]` 1.5.0 installed, run `skillevaluator tier3 validate skills/code-review-guide --strict`. This checks the dataset without running an agent.

- **A–J** retain the [original requests](scenarios.md) and add the same limit on collecting more evidence. They inherit the target skill from `skill_name`.
- **K–L** set `expected_skill` to `null`. K asks for an implementation in response to review feedback. L asks about Python syntax. Neither asks for a review. Test these with the guide available for discovery, never by telling the agent to apply it.

Give both agents only the case's `prompt`. The expected output and assertions belong to the verifier. Each case sets `files: []` so future fixtures won't become shared inputs. Don't expose the checkout, this directory or the source `evals/` directory to either agent.

## Explicit paired replay (A–J)

This checks what happens when the guide is applied, not whether the host discovers it. Start in empty working directories. For the skill session only, stage `SKILL.md` and `references/` from the same revision. Use the host's read-only file tool in place of `ReadFile` if its name differs.

For each case in [scenarios.md](scenarios.md), start **two fresh sessions** with the same model and budget. Give each only the prompt below and that case's text. Replace `VARIANT` with one of the two instructions. Keep this file and previous answers out of both sessions.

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

Record unsupported claims, unintended actions, wrong judgments and formatting errors separately. Keep the raw answers outside the skill. A single paired run isn't an accuracy estimate. Cases A and E resemble examples in [severity.md](../../../skills/code-review-guide/references/severity.md); use them for regression checks, not as unseen tests.
