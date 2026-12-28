# Evaluation notes

Each skill keeps its cases in its own `evals/` folder, in `skills/<name>/` or `experimental/<name>/`. This folder has what must stay out of there, because the agent or the strict dataset check would see it.

## Check a grader

`python-foundational` and `address-review` score the finished work with a `grader.py`. Before you pay for a run, check that the grader accepts good work and rejects bad work. You need Docker, but no model or API key.

Each skill's `controls.toml` lists prepared answers and the scores they should get. The script that makes each answer is in the folder named after its case. `nothing` has no script.

From a Magi checkout next to estack:

```sh
skill=address-review
uv run --locked --no-env-file --group live python -m magi.cli.live check-grader \
  ../estack/experimental/$skill --controls ../estack/docs/evals/$skill/controls.toml
```

Run this again after you change a grader, a case or its files. Magi's `docs/guides/testing-graders.md` explains the results.
