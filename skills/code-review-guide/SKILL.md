---
name: code-review-guide
description: >-
  INVOKE THIS SKILL when reviewing a diff or PR for code health, deciding if a
  change is ready to merge, drafting review comments (including from
  /pr-review-toolkit:review-pr findings), or choosing whether a comment blocks.
  Covers the code-health review standard, the dimensions it grades (design,
  complexity, tests, naming, comments, style), severity as impact × likelihood,
  and paste-ready comments labeled Blocking/Nit/Optional/FYI or with
  Conventional Comments prefixes (`issue (blocking):`, `note:`).
license: CC-BY-3.0 AND CC-BY-4.0
metadata:
  author: ewhanhan
  source: Adapted from https://google.github.io/eng-practices/review/ and https://microsoft.github.io/code-with-engineering-playbook/code-reviews/process-guidance/reviewer-guidance/
---

# Code review guide

**Request:** $ARGUMENTS

## Choose the task

Read [severity.md](references/severity.md) for every task. Use the user's request to choose what else to read and what to return:

- **Assess severity** (“Does this block?”): No other reference needed. Give the label and the reason it does or doesn't block. If a deciding fact is missing, say what would change the call.
- **Draft comments** (“Turn these findings into inline feedback”): Read [comments.md](references/comments.md). Return only the requested paste-ready comments.
- **Review a change** (“Can this PR merge?”): Read [review.md](references/review.md) and [comments.md](references/comments.md). Return a verdict for the requested scope and any findings.

Invoked without a request, review the working tree. **Only reviews get a merge verdict.**

A PR link in a request to phrase or classify one comment gives context, not a request to review the whole PR. If asked for both a label and a draft, use the comment's label to convey the decision.

## Code health standard

Favor changes that clearly improve overall code health, even if they're imperfect. Don't accept a net regression except in a genuine emergency. Compare with the base: distinguish problems the change introduces or worsens from ones it merely exposes.

- Technical facts and data outweigh personal preference.
- Apply the project's style guide to style questions. Judge design by engineering principles.
- When several designs are equally sound, respect the author's choice. Prefer local consistency when no stronger rule applies and consistency won't make the code worse.

## Ground each claim

Check each finding directly with tools. Cite `path:line` for code, and the relevant requirement, trace or test for the consequence. Never invent locations, behavior or test results.

When asked only to rephrase or classify supplied feedback, work from the supplied evidence. Preserve uncertainty and don't present the user's claims as independently verified.

For a claim about a library, framework, API or CLI, identify the version actually used from the manifest or lockfile. Check and cite matching official docs, local help or man pages, installed code, type definitions, stubs or vendored docs. Another version isn't proof.

If the evidence doesn't settle a point, label it as an inference. Limit absence claims to what you checked: “The export tests don't cover this case” differs from “No test covers it.”

Prefer a few consequential findings over a list of nits. Don't block a healthy change over polish or dilute a serious issue with filler.
