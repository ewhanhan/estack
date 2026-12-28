# Does this finding block?

Judge **impact × likelihood after merge** in the configurations and workflows the team actually uses. What would break, for whom, and under what conditions?

A cheap fix doesn't make a problem more severe. A costly fix doesn't make a blocker optional.

## Blocking

Use **Blocking** when the change:

- breaks a documented or routine workflow;
- risks data loss or corruption, or introduces a security issue in normal use;
- omits behavior or tests explicitly required by the acceptance criteria; or
- leaves overall code health worse than the base, for example by making a critical invariant harder to maintain across multiple implementations.

Identify the evidence for the consequence. Don't treat an unverified claim as a confirmed failure. If a required fact is missing, explain the conditional decision.

## Non-blocking

Absent a blocking reason, default to non-blocking for uncommon settings, tests that only guard against a future regression and design cleanup in a change that improves code health.

- **Optional** (or **Consider**): a worthwhile improvement the author may defer.
- **Nit:** minor polish, such as a local naming or formatting preference.
- **FYI:** useful context with no change requested in this PR.
- **Praise:** a specific choice worth recognizing. Never invent one.

## Boundary cases

- A new export drops rows on the documented default path: **Blocking**. An extra test for unchanged export behavior: **Optional**, unless the ticket requires that test.
- A rarely used mode truncates a preview label: usually **Optional**. The same mode silently discards saved work: **Blocking**. Low usage doesn't erase the consequence.
- A refactor exposes existing duplication: suggest follow-up if useful. If it introduces two conflicting sources of truth for the same rule, explain the resulting regression.

## Emergencies

Only a genuine emergency can justify accepting a temporary decline in code health: a narrow fix for major production impact, an imminent launch rollback, a pressing legal issue or a major security hole. A deadline alone doesn't qualify.

Explain the tradeoff, name the deferred cleanup and recommend a tracked follow-up. Keep any remaining merge blockers explicit.
