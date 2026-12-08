"""Behaviour of `score_repo.py` through its command line.

Run from this folder: `uv run --python 3.12 --with pytest --with 'pydantic>=2.14.4' pytest -q test_score_repo.py`.
"""

import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

import pytest

import score_repo

DOCUMENTED_TEXT_LIMIT = 250_000
STRUCTURED_RECORD = (
    "# ADR\n\n## Context\n\nWhy.\n\n## Decision\n\nWhat.\n\nStatus: accepted\n"
)


class CliResult(NamedTuple):
    out: str
    err: str


type Cli = Callable[..., CliResult]


@pytest.fixture
def cli(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> Cli:
    def run(*argv: str) -> CliResult:
        monkeypatch.setattr(sys, "argv", ["score_repo.py", *argv])
        assert score_repo.main() == 0
        captured = capsys.readouterr()
        return CliResult(captured.out, captured.err)

    return run


def put(root: Path, relpath: str, text: str = "x\n") -> Path:
    path = root / relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("setup_page", "expected_score"),
    [
        ("[a](a.md) [b](b.md) [c](guide/c.md)\n", 3),
        ("[site](https://example.com)\n", 2),
    ],
)
def test_structured_docs_counts_relative_links_in_every_docs_page(
    tmp_path: Path, cli: Cli, setup_page: str, expected_score: int
) -> None:
    put(tmp_path, "docs/README.md", "# Docs\n")
    put(tmp_path, "docs/setup.md", setup_page)
    put(tmp_path, "docs/guide/c.md")

    report = json.loads(cli(str(tmp_path), "--metric", "structured_docs").out)

    assert report["metrics"]["structured_docs"]["score"] == expected_score


@pytest.mark.parametrize(
    "config", [".pre-commit-config.yaml", ".pre-commit-config.yml"]
)
def test_lint_evidence_names_the_pre_commit_config_that_exists(
    tmp_path: Path, cli: Cli, config: str
) -> None:
    put(tmp_path, "ruff.toml")
    put(tmp_path, config)

    report = json.loads(cli(str(tmp_path), "--metric", "lint_format_gates").out)

    evidence = report["metrics"]["lint_format_gates"]["evidence"]
    assert [item for item in evidence if item.startswith(".pre-commit")] == [config]


@pytest.mark.parametrize(
    ("late_records", "expected_score"), [(STRUCTURED_RECORD, 3), ("Notes.\n", 2)]
)
def test_decision_records_reads_every_record(
    tmp_path: Path, cli: Cli, late_records: str, expected_score: int
) -> None:
    for number in range(1, 11):
        put(tmp_path, f"docs/adr/{number:04d}-early.md", "Notes.\n")
    for number in (11, 12):
        put(tmp_path, f"docs/adr/{number:04d}-late.md", late_records)

    report = json.loads(cli(str(tmp_path), "--metric", "decision_records").out)

    assert report["metrics"]["decision_records"]["score"] == expected_score


@pytest.mark.parametrize(
    ("size", "unread"),
    [
        (DOCUMENTED_TEXT_LIMIT, []),
        (DOCUMENTED_TEXT_LIMIT + 1, [{"path": "README.md", "reason": "too_large"}]),
    ],
)
def test_files_over_the_text_limit_are_reported_unread(
    tmp_path: Path, cli: Cli, size: int, unread: list[dict[str, str]]
) -> None:
    put(tmp_path, "README.md", "x" * size)

    report = json.loads(cli(str(tmp_path)).out)

    assert report["unread_files"] == unread


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read a file whatever its mode")
def test_files_that_cannot_be_opened_are_reported_unread(
    tmp_path: Path, cli: Cli
) -> None:
    put(tmp_path, "docs/README.md").chmod(0)

    report = json.loads(cli(str(tmp_path)).out)

    assert report["unread_files"] == [
        {"path": "docs/README.md", "reason": "unreadable"}
    ]


def test_unread_files_in_a_nested_scope_are_relative_to_the_repository(
    tmp_path: Path, cli: Cli
) -> None:
    put(tmp_path, "svc/package.json", '{"scripts": {"test": "x"}}')
    put(tmp_path, "svc/README.md", "x" * (DOCUMENTED_TEXT_LIMIT + 1))

    report = json.loads(cli(str(tmp_path), "--scope", "svc").out)

    assert report["unread_files"] == [{"path": "svc/README.md", "reason": "too_large"}]


UNPARSABLE_MANIFEST = [{"path": "web/package.json", "reason": "unparsable"}]


@pytest.mark.parametrize(
    ("manifest", "unread"),
    [
        pytest.param("{", UNPARSABLE_MANIFEST, id="invalid JSON"),
        pytest.param("[]", UNPARSABLE_MANIFEST, id="not an object"),
        pytest.param(
            '{"scripts": null}', UNPARSABLE_MANIFEST, id="scripts not an object"
        ),
        pytest.param("{}", [], id="no scripts"),
        pytest.param('{"scripts": {"test": 1}}', [], id="scripts"),
        pytest.param(
            "x" * (DOCUMENTED_TEXT_LIMIT + 1),
            [{"path": "web/package.json", "reason": "too_large"}],
            id="over the text limit",
        ),
    ],
)
def test_package_json_that_cannot_be_parsed_is_reported(
    tmp_path: Path, cli: Cli, manifest: str, unread: list[dict[str, str]]
) -> None:
    put(tmp_path, "web/package.json", manifest)

    report = json.loads(cli(str(tmp_path), "--metric", "task_entrypoints").out)

    assert report["unread_files"] == unread


def test_markdown_lists_unread_files(tmp_path: Path, cli: Cli) -> None:
    put(tmp_path, "README.md", "x" * (DOCUMENTED_TEXT_LIMIT + 1))

    markdown = cli(str(tmp_path), "--format", "markdown").out

    assert "## Unread Files\n\n- `README.md`: too_large\n" in markdown


def test_list_scopes_warns_about_unread_files_on_stderr(
    tmp_path: Path, cli: Cli
) -> None:
    put(tmp_path, "README.md", "x" * (DOCUMENTED_TEXT_LIMIT + 1))

    result = cli(str(tmp_path), "--list-scopes")

    assert json.loads(result.out) == []
    assert result.err == "Not read (too_large): README.md\n"


@pytest.mark.parametrize(
    ("pattern", "excluded"),
    [("svc/extra", True), ("svc/*/CLAUDE.md", True), ("extra", False)],
)
def test_excludes_in_a_nested_scope_are_paths_from_the_repository_root(
    tmp_path: Path, cli: Cli, pattern: str, *, excluded: bool
) -> None:
    put(tmp_path, "svc/package.json", '{"scripts": {"test": "x"}}')
    put(tmp_path, "svc/extra/CLAUDE.md", "# Guide\n")

    report = json.loads(
        cli(
            str(tmp_path),
            "--scope",
            "svc",
            "--exclude",
            pattern,
            "--metric",
            "agent_repo_map",
        ).out
    )

    assert (
        "extra/CLAUDE.md" in report["metrics"]["agent_repo_map"]["evidence"]
    ) is not excluded


@pytest.mark.parametrize(
    ("folder", "readme", "routed"),
    [
        ("server", "Work happens in `server/`.\n", True),
        ("Server", "Work happens in `Server/`.\n", True),
        ("Server", "Work happens elsewhere.\n", False),
    ],
)
def test_readme_routing_reaches_a_scope_whatever_its_case(
    tmp_path: Path, cli: Cli, folder: str, readme: str, *, routed: bool
) -> None:
    put(tmp_path, "README.md", readme)
    put(tmp_path, f"{folder}/package.json", '{"scripts": {"test": "x"}}')

    scopes = json.loads(cli(str(tmp_path), "--list-scopes").out)

    assert ("root_routes_here:README.md" in scopes[0]["signals"]) is routed


@pytest.mark.parametrize(
    ("manifest", "tasks"),
    [
        ("[]", []),
        ('{"scripts": null}', []),
        ("{", []),
        (
            '{"scripts": {"test": 1, "build": "vite build"}}',
            ["task:build", "task:test"],
        ),
    ],
)
def test_package_json_script_names_become_tasks(
    tmp_path: Path, cli: Cli, manifest: str, tasks: list[str]
) -> None:
    put(tmp_path, "web/package.json", manifest)

    report = json.loads(cli(str(tmp_path), "--metric", "task_entrypoints").out)

    evidence = report["metrics"]["task_entrypoints"]["evidence"]
    assert [item for item in evidence if item.startswith("task:")] == tasks
