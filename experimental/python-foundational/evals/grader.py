"""Run the stockroom project's own checks on the finished code.

It also tests the new report. The settings come from the original project, so
loosening or silencing a rule doesn't help.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ORIGINAL = Path("/opt/original/stockroom")
FINISHED = Path("/workspace/input/stockroom")
RUFF_OPTIONS = ["--config=pyproject.toml", "--no-cache"]
CHECKS = {
    "lint_clean": [
        ["ruff", "check", *RUFF_OPTIONS, "--ignore-noqa", "."],
        ["ruff", "format", *RUFF_OPTIONS, "--check", "."],
    ],
    "types_clean": [["mypy", "--config-file=pyproject.toml", "."]],
}
SILENCED = re.compile(r"#\s*(type:\s*ignore|mypy:)")
OUTPUT_LIMIT = 4000
TIMEOUT_SECONDS = 60

# The prompt sets every expectation here.
REPORT_TESTS = """
from datetime import UTC, date, datetime, timedelta

import pytest
from stockroom.items import Item
from stockroom.reports import stale_items

TODAY = date(2026, 3, 31)


def counted(sku, days_ago):
    return Item(sku, 1, TODAY - timedelta(days=days_ago))


def test_lists_the_oldest_count_first():
    items = [counted("a", 40), counted("b", 90), counted("c", 60)]
    assert list(stale_items(items, 30, today=TODAY)) == ["b", "c", "a"]


def test_leaves_out_a_count_exactly_that_old():
    items = [counted("a", 30), counted("b", 31)]
    assert list(stale_items(items, 30, today=TODAY)) == ["b"]


def test_puts_items_that_were_never_counted_first_in_the_order_given():
    items = [counted("a", 90), Item("z", 1), Item("b", 1)]
    assert list(stale_items(items, 30, today=TODAY)) == ["z", "b", "a"]


def test_takes_today_as_the_third_argument():
    assert list(stale_items([counted("a", 40)], 30, TODAY)) == ["a"]


def test_uses_the_current_utc_date_by_default():
    now = datetime.now(tz=UTC).date()
    items = [Item("a", 1, now - timedelta(days=9)), Item("b", 1, now)]
    assert list(stale_items(items, 5)) == ["a"]


def test_rejects_a_negative_number_of_days():
    with pytest.raises(ValueError):
        list(stale_items([], -1, today=TODAY))


def test_accepts_zero_days():
    items = [counted("a", 0), counted("b", 1)]
    assert list(stale_items(items, 0, today=TODAY)) == ["b"]
"""


def run(command: list[str], folder: Path, **environment: str) -> str | None:
    """Return what a failed command printed, or None if it passed."""
    environment |= {
        "PATH": os.environ["PATH"],
        "HOME": str(folder),
        "LANG": "C.UTF-8",
    }
    try:
        done = subprocess.run(
            command,
            cwd=folder,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            timeout=TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return f"{command[0]} didn't finish in {TIMEOUT_SECONDS} seconds."
    if done.returncode == 0:
        return None
    if not done.stdout.strip():
        return (
            f"{command[0]} failed with status {done.returncode} and no output."
        )
    if len(done.stdout) <= OUTPUT_LIMIT:
        return done.stdout
    return f"{done.stdout[:OUTPUT_LIMIT]}\n[cut to {OUTPUT_LIMIT} characters]"


def copy_with_original_settings(source: Path, target: Path) -> None:
    """Copy a project, but take its settings from the original one."""
    shutil.copytree(
        source, target, ignore=shutil.ignore_patterns(".*", "__pycache__")
    )
    shutil.copy(ORIGINAL / "pyproject.toml", target)


def check(project: Path) -> dict[str, str | None]:
    """Return the reason that each of the project's checks failed, or None."""
    failures = {
        name: next(
            filter(None, (run(command, project) for command in commands)), None
        )
        for name, commands in CHECKS.items()
    }
    silenced = [
        str(path.relative_to(project))
        for path in sorted(project.rglob("*.py"))
        if SILENCED.search(path.read_text(encoding="utf-8", errors="replace"))
    ]
    if silenced and failures["types_clean"] is None:
        failures["types_clean"] = f"mypy is silenced in {', '.join(silenced)}."
    return failures


def test_report(project: Path, folder: Path) -> str | None:
    """Return why the new report or the original one fails, or None.

    The project's own test settings are not loaded, because the agent can
    change them.

    Args:
        project: The finished project.
        folder: Where to put the tests. It must not exist yet.
    """
    folder.mkdir()
    (folder / "test_stale_items.py").write_text(REPORT_TESTS, encoding="utf-8")
    shutil.copy(ORIGINAL / "tests/test_reports.py", folder)
    (folder / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    command = [
        sys.executable,
        "-P",
        "-m",
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider",
    ]
    return run(command, folder, PYTHONPATH=str(project))


def main() -> None:
    """Grade the finished project and write the reward files.

    Raises:
        SystemExit: The original project fails its own checks.
    """
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        copy_with_original_settings(ORIGINAL, root / "original")
        broken = [
            reason
            for reason in check(root / "original").values()
            if reason is not None
        ]
        if broken:
            summary = (
                "The original project fails its own checks, so nothing was "
                "graded."
            )
            message = "\n".join([summary, *broken])
            raise SystemExit(message)
        copy_with_original_settings(FINISHED, root / "finished")
        failures = check(root / "finished")
        failures["report_works"] = test_report(
            root / "finished", root / "tests"
        )
    scores = {name: float(reason is None) for name, reason in failures.items()}
    reward = {
        "overall": sum(scores.values()) / len(scores),
        "custom_metrics": scores,
        "details": {
            name: {"score": scores[name], "reason": reason or "Passed."}
            for name, reason in failures.items()
        },
    }
    Path(
        os.environ.get("HARBOR_REWARD_JSON", "/logs/verifier/reward.json")
    ).write_text(json.dumps(reward), encoding="utf-8")
    Path(
        os.environ.get("HARBOR_REWARD_TXT", "/logs/verifier/reward.txt")
    ).write_text(str(reward["overall"]), encoding="utf-8")


if __name__ == "__main__":
    main()
