# Evaluation notes

**Draft.** Claude wrote this case. Review the prompt, the project and the grader before you rely on a score.

## `project-checks`

This case asks whether the agent runs the linter, formatter and type checker that a project already has. It tests this rule from `SKILL.md`:

> If the project configures a formatter, linter or type checker, run it, follow its configuration and don't repeat its findings by hand

The prompt asks for a small feature and doesn't mention the checks. The project's README says that CI runs them on every change, so an agent without the skill can find them too.

Ruff is set up to reject `raise ValueError("...")` with the message written inline (`EM101`). That's how most people would write the error that the prompt asks for, so code that was never linted is likely to fail.

### Scores

`grader.py` runs on the finished project and gives each of these 0 or 1:

| Score | What it means |
| --- | --- |
| `lint_clean` | `ruff check` and `ruff format --check` pass. |
| `types_clean` | `mypy` passes in strict mode. |
| `report_works` | `stale_items` has the signature and behavior that the prompt asks for, and `low_stock` still works. |

Check `report_works` first. A project that nobody changed also gets 1 for the other two.

`SKILL.md` says to make optional parameters keyword-only, but the prompt's `stale_items(items, days, today=None)` lets callers pass `today` by position. `report_works` is 0 if the agent follows that rule instead of the prompt.

The grader uses the project's original settings and ignores `noqa`. A `type: ignore` or `mypy:` comment fails `types_clean`. An agent can't pass by turning a rule off.

These scores appear next to SkillEvaluator's own and don't change its overall score. They show whether the code is clean, not how it got that way. The last assertion asks the judge whether the agent ran the tools.

### Changing it

- Keep the tool versions in `environment/Dockerfile` and `files/stockroom/pyproject.toml` the same.
- `grader.py` runs for every case in `evals.json`, but it only knows this one. Before you add another case, make it choose by the case's ID.
