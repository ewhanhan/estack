"""Behaviour of `slice-path.py` through its command line, on real git repos.

Run with `uv run --locked pytest tests/atomic-commits`. The tests live outside
the skill, because `skills add` copies everything in a skill's folder.
"""

import contextlib
import json
import os
import subprocess
import tempfile
import time
from collections.abc import Callable, Generator, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / "skills" / "atomic-commits" / "scripts" / "slice-path.py"

# People run the script with python3, which is 3.9 on macOS.
PYTHON = os.environ.get("SCRIPT_PYTHON", "/usr/bin/python3")

# The exit codes that `slice-path.py --help` promises.
OK, USAGE, NOTHING_SELECTED, INVALID, GIT_FAILED, CONFLICT = 0, 2, 3, 4, 5, 6

# Nothing from the caller may leak in: a git hook sets GIT_DIR, and a user's
# config can sign commits.
ENV = {
    **{
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_")
    },
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}

Selector = Mapping[str, object]
Commit = tuple[str, Mapping[str, Sequence[Selector]]]


def decode(data: bytes) -> str:
    return data.decode("utf-8", "surrogateescape")


def encode(text: str) -> bytes:
    return text.encode("utf-8", "surrogateescape")


class Result(NamedTuple):
    """How a run of the script ended."""

    code: int
    out: str
    err: str


class Repo:
    """A git repository whose text helpers keep every byte.

    Line endings are included.
    """

    def __init__(self, root: Path) -> None:
        """Create an empty repository in `root`."""
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        self.git("init", "--quiet", "--initial-branch=main")

    def git(self, *args: str, stdin: str = "") -> str:
        """Return what a git command prints; it must succeed."""
        done = subprocess.run(
            ["git", *args],
            cwd=self.root,
            env=ENV,
            input=encode(stdin),
            capture_output=True,
            check=False,
        )
        assert done.returncode == 0, f"git {args}: {decode(done.stderr)}"
        return decode(done.stdout)

    def slice_path(self, *args: str, stdin: str = "", cwd: str = ".") -> Result:
        """Return the result of the script, whatever it is."""
        done = subprocess.run(
            [PYTHON, str(SCRIPT), *args],
            cwd=self.root / cwd,
            env=ENV,
            input=encode(stdin),
            capture_output=True,
            check=False,
        )
        return Result(done.returncode, decode(done.stdout), decode(done.stderr))

    def write(self, path: str, text: str) -> None:
        """Write a working file."""
        full = self.root / path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_bytes(encode(text))

    def read(self, path: str) -> str:
        """Return a working file."""
        return decode((self.root / path).read_bytes())

    def commit(self, message: str, **files: str) -> None:
        """Write the files and commit everything."""
        for path, text in files.items():
            self.write(path, text)
        self.git("add", "--all")
        self.git("commit", "--quiet", "--allow-empty", "-m", message)

    def staged(self, path: str) -> str:
        """Return a file as the index holds it."""
        return self.git("cat-file", "blob", f":{path}")

    def committed(self, path: str, rev: str = "HEAD") -> str:
        """Return a file as a commit holds it."""
        return self.git("cat-file", "blob", f"{rev}:{path}")

    def staged_changes(self) -> list[str]:
        """Return the status and name of every file with staged changes."""
        return self.git("diff", "--cached", "--name-status").splitlines()

    def log(self) -> list[str]:
        """Return the commit messages, oldest first."""
        return self.git("log", "--reverse", "--format=%s").splitlines()

    def pre_commit(self, script: str) -> None:
        """Install a pre-commit hook."""
        hook = self.root / ".git" / "hooks" / "pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
        hook.chmod(0o755)

    def drop_hook(self) -> None:
        """Remove the pre-commit hook."""
        (self.root / ".git" / "hooks" / "pre-commit").unlink()

    def plan(self, *commits: Commit, flags: Sequence[str] = ()) -> Result:
        """Return the result of a plan with these commits."""
        plan = {
            "commits": [
                {
                    "message": message,
                    "files": [
                        {"path": path, "select": select}
                        for path, select in files.items()
                    ],
                }
                for message, files in commits
            ]
        }
        return self.slice_path("plan", "-", *flags, stdin=json.dumps(plan))


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path / "repo")


# === Selecting lines ===

BEFORE = "alpha\n    beta\ngamma\ndelta\n"
AFTER = (
    "alpha\n    beta two\n    added one\n    added two\ngamma\ndelta\ntail\n"
)


@pytest.mark.parametrize(
    ("selectors", "expected"),
    [
        pytest.param(
            ["--add", "beta two"],
            "alpha\n    beta\n    beta two\ngamma\ndelta\n",
            id="add-ignores-indentation-and-lands-below-the-kept-old-line",
        ),
        pytest.param(["--del", "beta"], "alpha\ngamma\ndelta\n", id="del"),
        pytest.param(
            ["--regex", r"^\+.*two$"],
            "alpha\n    beta\n    beta two\n    added two\ngamma\ndelta\n",
            id="regex-sees-the-sign",
        ),
        pytest.param(
            ["--lines", "2"],
            "alpha\n    beta two\ngamma\ndelta\n",
            id="one-line-number-takes-both-sides-of-a-replaced-line",
        ),
        pytest.param(
            ["--lines", "3-4"],
            "alpha\n    beta\n    added one\n    added two\ngamma\ndelta\n",
            id="line-range-includes-both-ends",
        ),
        pytest.param(
            ["--add", "beta two", "--follow", "1"],
            "alpha\n    beta\n    beta two\n    added one\ngamma\ndelta\n",
            id="follow-takes-that-many-more-lines",
        ),
        pytest.param(
            ["--add", "beta two", "--follow", "9"],
            "alpha\n    beta\n    beta two\n    added one\n    added two\n"
            "gamma\ndelta\n",
            id="follow-stops-at-an-unchanged-line",
        ),
        pytest.param(
            ["--add", "added one", "--block"],
            "alpha\n    beta two\n    added one\n    added two\ngamma\ndelta\n",
            id="block-takes-the-whole-run-and-no-other",
        ),
        pytest.param(
            ["--add", "tail", "--del", "beta"],
            "alpha\ngamma\ndelta\ntail\n",
            id="selectors-add-up",
        ),
        pytest.param(["--all"], AFTER, id="all"),
    ],
)
def test_stage_takes_exactly_the_selected_lines(
    repo: Repo, selectors: list[str], expected: str
) -> None:
    repo.commit("base", f=BEFORE)
    repo.write("f", AFTER)

    result = repo.slice_path("stage", "f", *selectors)

    assert result.code == OK, result.err
    assert repo.staged("f") == expected
    assert repo.read("f") == AFTER


def test_show_numbers_lines_as_the_working_file_does(repo: Repo) -> None:
    repo.commit("base", f=BEFORE)
    repo.write("f", AFTER)

    shown = repo.slice_path("show", "f").out

    rows = [line.split(maxsplit=2) for line in shown.splitlines()[2:]]
    assert [row for row in rows if row[1] in "+-"] == [
        ["2", "-", "beta"],
        ["2", "+", "beta two"],
        ["3", "+", "added one"],
        ["4", "+", "added two"],
        ["7", "+", "tail"],
    ]


def test_show_ignores_the_users_diff_config(repo: Repo) -> None:
    repo.commit("base", f=BEFORE)
    repo.write("f", AFTER)
    plain = repo.slice_path("show", "f").out

    for setting in ("diff.noprefix=true", "diff.context=0", "color.ui=always"):
        repo.git("config", *setting.split("="))

    assert repo.slice_path("show", "f").out == plain


def test_stage_adds_to_what_is_already_staged(repo: Repo) -> None:
    repo.commit("base", f=BEFORE)
    repo.write("f", AFTER)
    repo.slice_path("stage", "f", "--add", "tail")

    repo.slice_path("stage", "f", "--del", "beta")

    assert repo.staged("f") == "alpha\ngamma\ndelta\ntail\n"


def test_stage_dry_run_prints_the_change_and_stages_nothing(repo: Repo) -> None:
    repo.commit("base", f=BEFORE)
    repo.write("f", AFTER)

    result = repo.slice_path("stage", "f", "--dry-run", "--add", "tail")

    assert result.code == OK
    assert "\n+tail\n" in result.out
    assert "added one" not in result.out
    assert repo.staged_changes() == []


def test_one_selector_without_a_match_stages_nothing(repo: Repo) -> None:
    repo.commit("base", f=BEFORE)
    repo.write("f", AFTER)

    result = repo.slice_path("stage", "f", "--add", "tail", "--add", "absent")

    assert result.code == NOTHING_SELECTED
    assert repo.staged_changes() == []


@pytest.mark.parametrize(
    "arguments",
    [
        pytest.param([], id="no-selector"),
        pytest.param(["--hunk", "1"], id="hunk-number-that-each-stage-shifts"),
        pytest.param(
            ["--follow", "1", "--add", "tail"], id="modifier-before-selector"
        ),
        pytest.param(["--lines", "4-3"], id="reversed-range"),
        pytest.param(["--regex", "("], id="broken-regex"),
        pytest.param(
            ["--lines", "2", "--block"], id="modifier-on-line-numbers"
        ),
    ],
)
def test_stage_rejects_a_wrong_command_line(
    repo: Repo, arguments: list[str]
) -> None:
    repo.commit("base", f=BEFORE)
    repo.write("f", AFTER)

    assert repo.slice_path("stage", "f", *arguments).code == USAGE
    assert repo.staged_changes() == []


# === File content and kinds ===


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        pytest.param(
            "a", "a\nb\n", "a\nb\n", id="old-file-has-no-final-newline"
        ),
        pytest.param(
            "a", "x\nb\n", "a\nb\n", id="kept-last-line-gains-a-newline"
        ),
        pytest.param("a\n", "a\nb", "a\nb", id="new-line-has-no-final-newline"),
        pytest.param("a\r\n", "a\r\nb\r\n", "a\r\nb\r\n", id="crlf"),
        pytest.param(
            "a\xa0\f\n", "a\xa0\f\nb\n", "a\xa0\f\nb\n", id="form-feed"
        ),
        pytest.param(
            "\udcff\n", "\udcff\nb\udcfe\n", "\udcff\nb\udcfe\n", id="not-utf8"
        ),
        pytest.param("", "b\n", "b\n", id="empty-file"),
    ],
)
def test_added_line_keeps_the_files_bytes(
    repo: Repo, before: str, after: str, expected: str
) -> None:
    repo.commit("base", f=before)
    repo.write("f", after)

    result = repo.slice_path("stage", "f", "--add", "b")

    assert result.code == OK, result.err
    assert repo.staged("f") == expected


def test_untracked_file_slices_without_intent_to_add(repo: Repo) -> None:
    repo.commit("base")
    repo.write("new", "one\ntwo\n")

    repo.slice_path("stage", "new", "--add", "two")

    assert repo.staged_changes() == ["A\tnew"]
    assert repo.staged("new") == "two\n"


def test_part_of_a_deleted_file_can_go_first(repo: Repo) -> None:
    repo.commit("base", f="one\ntwo\n")
    (repo.root / "f").unlink()

    repo.slice_path("stage", "f", "--del", "one")
    part = (repo.staged_changes(), repo.staged("f"))
    repo.slice_path("stage", "f", "--all")

    assert part == (["M\tf"], "two\n")
    assert repo.staged_changes() == ["D\tf"]


def test_mode_change_goes_with_the_first_slice(repo: Repo) -> None:
    repo.commit("base", f="one\n")
    repo.write("f", "one\ntwo\nthree\n")
    (repo.root / "f").chmod(0o755)

    repo.slice_path("stage", "f", "--add", "two")

    assert repo.git("ls-files", "--stage", "f").startswith("100755 ")
    assert repo.staged("f") == "one\ntwo\n"


def test_line_ending_conversion_applies_to_what_is_staged(repo: Repo) -> None:
    repo.commit("base", f="one\n")
    repo.git("config", "core.autocrlf", "true")
    repo.write("f", "one\r\ntwo\r\nthree\r\n")

    repo.slice_path("stage", "f", "--add", "two")

    assert repo.staged("f") == "one\ntwo\n"


@pytest.mark.parametrize(
    "name",
    ["with space", "ünï", "[a]*", "-dash"],
    ids=["space", "unicode", "glob", "dash"],
)
def test_file_name_is_taken_literally(repo: Repo, name: str) -> None:
    repo.commit("base", **{name: "one\n", "a": "one\n"})
    repo.write(name, "one\ntwo\n")
    repo.write("a", "one\ntwo\n")

    repo.slice_path("stage", "--all", "--", name)

    assert repo.git("diff", "--cached", "--name-only", "-z") == f"{name}\0"


def test_paths_are_relative_to_the_current_directory(repo: Repo) -> None:
    repo.commit("base", **{"f": "one\n", "dir/f": "one\n"})
    repo.write("f", "one\ntwo\n")
    repo.write("dir/f", "one\ntwo\n")

    repo.slice_path("stage", "f", "--all", cwd="dir")

    assert repo.staged_changes() == ["M\tdir/f"]


def binary(repo: Repo) -> None:
    repo.write("f", "one\0two\n")


def ignored(repo: Repo) -> None:
    repo.write(".git/info/exclude", "new\n")
    repo.write("new", "one\n")


def directory(repo: Repo) -> None:
    (repo.root / "dir").mkdir()


def submodule(repo: Repo) -> None:
    head = repo.git("rev-parse", "HEAD").strip()
    repo.git("update-index", "--add", "--cacheinfo", f"160000,{head},sub")


def unmerged(repo: Repo) -> None:
    blob = repo.git("rev-parse", "HEAD:f").strip()
    stages = "".join(f"100644 {blob} {stage}\tf\n" for stage in (1, 2, 3))
    repo.git("update-index", "--index-info", stdin=f"0 {'0' * 40}\tf\n{stages}")


def unchanged(_: Repo) -> None:
    """Leaves the repository as it is."""


@pytest.mark.parametrize(
    ("arrange", "path", "code"),
    [
        pytest.param(unchanged, "f", NOTHING_SELECTED, id="unchanged"),
        pytest.param(unchanged, "absent", INVALID, id="missing"),
        pytest.param(unchanged, "../f", INVALID, id="outside-the-repository"),
        pytest.param(directory, "dir", INVALID, id="directory"),
        pytest.param(ignored, "new", INVALID, id="ignored"),
        pytest.param(binary, "f", INVALID, id="binary"),
        pytest.param(submodule, "sub", INVALID, id="submodule"),
        pytest.param(unmerged, "f", CONFLICT, id="unmerged"),
    ],
)
def test_path_that_cannot_be_sliced_is_refused(
    repo: Repo, arrange: Callable[[Repo], None], path: str, code: int
) -> None:
    repo.commit("base", f="one\n")
    arrange(repo)
    index = repo.git("ls-files", "--stage")

    assert repo.slice_path("stage", path, "--all").code == code
    assert repo.git("ls-files", "--stage") == index


def test_running_outside_a_repository_fails(tmp_path: Path) -> None:
    done = subprocess.run(
        [PYTHON, str(SCRIPT), "show", "f"],
        cwd=tmp_path,
        env={**ENV, "GIT_CEILING_DIRECTORIES": str(tmp_path.parent)},
        capture_output=True,
        check=False,
    )

    assert done.returncode == GIT_FAILED


# === Committing one slice ===


def test_stage_with_a_message_commits_only_the_slice(repo: Repo) -> None:
    repo.commit("base", f=BEFORE)
    repo.write("f", AFTER)

    result = repo.slice_path("stage", "f", "--add", "tail", "-m", "add tail")

    assert result.code == OK, result.err
    assert repo.log() == ["base", "add tail"]
    assert repo.committed("f") == BEFORE + "tail\n"
    assert repo.staged_changes() == []
    assert repo.read("f") == AFTER


def test_stage_with_a_message_refuses_other_staged_changes(repo: Repo) -> None:
    repo.commit("base", f=BEFORE, other="one\n")
    repo.write("f", AFTER)
    repo.write("other", "two\n")
    repo.git("add", "other")

    result = repo.slice_path("stage", "f", "--add", "tail", "-m", "add tail")

    assert result.code == CONFLICT
    assert repo.log() == ["base"]
    assert repo.staged_changes() == ["M\tother"]


# === Plans ===

# Eight unchanged lines keep the edits at the two ends in separate hunks.
MIDDLE = "".join(f"middle {n}\n" for n in range(8))
FIRST: Commit = ("first", {"f": [{"add": "first"}]})
SECOND: Commit = ("second", {"f": [{"add": "second"}]})
EDITED = f"first\n{MIDDLE}second\n"
REJECT_SECOND = "! git diff --cached | grep -q '^+second'"


@pytest.fixture
def edited(repo: Repo) -> Repo:
    repo.commit("base", f=MIDDLE)
    repo.write("f", EDITED)
    return repo


def test_plan_splits_one_file_into_commits(edited: Repo) -> None:
    result = edited.plan(SECOND, FIRST)

    assert result.code == OK, result.err
    assert edited.log() == ["base", "second", "first"]
    assert edited.committed("f", "HEAD~1") == f"{MIDDLE}second\n"
    assert edited.committed("f") == EDITED
    assert not edited.git("status", "--porcelain")


def test_plan_hunk_numbers_hold_for_every_commit(edited: Repo) -> None:
    edited.plan(("one", {"f": [{"hunk": 1}]}), ("two", {"f": [{"hunk": [2]}]}))

    assert edited.committed("f", "HEAD~1") == f"first\n{MIDDLE}"
    assert edited.committed("f") == EDITED


def test_plan_commit_can_span_created_deleted_and_changed_files(
    edited: Repo,
) -> None:
    edited.commit("more", f=MIDDLE, old="x\n")
    edited.write("f", EDITED)
    edited.write("new", "x\n")
    (edited.root / "old").unlink()

    edited.plan((
        "all",
        {path: [{"all": True}] for path in ("f", "new", "old")},
    ))

    changes = edited.git("show", "--no-renames", "--name-status", "--format=")
    assert changes.splitlines() == ["M\tf", "A\tnew", "D\told"]


def test_plan_makes_the_first_commit_of_a_repository(repo: Repo) -> None:
    repo.write("f", "one\ntwo\n")

    repo.plan(
        ("one", {"f": [{"add": "one"}]}), ("two", {"f": [{"add": "two"}]})
    )

    assert repo.log() == ["one", "two"]
    assert repo.committed("f", "HEAD~1") == "one\n"


def test_plan_dry_run_shows_each_commit_and_makes_none(edited: Repo) -> None:
    result = edited.plan(FIRST, SECOND, flags=("--dry-run",))

    assert result.code == OK, result.err
    first, second = result.out.split("# commit 2/2")
    assert ("+first" in first, "+second" in first) == (True, False)
    assert ("+first" in second, "+second" in second) == (False, True)
    assert edited.log() == ["base"]
    assert edited.staged_changes() == []


def test_plan_reports_lines_no_commit_takes_and_leaves_them(
    edited: Repo,
) -> None:
    result = edited.plan(FIRST)

    assert result.code == OK
    assert "left unstaged: 'f' (1 change line(s))" in result.err
    assert edited.committed("f") == f"first\n{MIDDLE}"
    assert edited.read("f") == EDITED


@pytest.mark.parametrize(
    ("last_commit", "code"),
    [
        pytest.param(
            ("again", {"f": [{"lines": "1"}]}), INVALID, id="line-taken-twice"
        ),
        pytest.param(
            ("absent", {"f": [{"add": "absent"}]}),
            NOTHING_SELECTED,
            id="no-match",
        ),
        pytest.param(
            ("hunk", {"f": [{"hunk": 3}]}), INVALID, id="no-such-hunk"
        ),
    ],
)
def test_plan_with_one_bad_commit_makes_no_commit(
    edited: Repo, last_commit: Commit, code: int
) -> None:
    assert edited.plan(FIRST, last_commit).code == code
    assert edited.log() == ["base"]
    assert edited.staged_changes() == []


def file_step(**fields: object) -> dict[str, object]:
    step = {"path": "f", "select": [{"all": True}], **fields}
    return {"commits": [{"message": "m", "files": [step]}]}


TWICE = {"path": "f", "select": [{"add": "first"}]}


@pytest.mark.parametrize(
    "plan",
    [
        pytest.param([], id="not-an-object"),
        pytest.param({"commits": []}, id="no-commits"),
        pytest.param({"commits": [{"files": [TWICE]}]}, id="no-message"),
        pytest.param(
            {"commits": [{"message": "m", "files": [TWICE, TWICE]}]},
            id="file-listed-twice",
        ),
        pytest.param(file_step(extra=1), id="unknown-key"),
        pytest.param(file_step(select=[]), id="no-selector"),
        pytest.param(
            file_step(select=[{"add": "a", "del": "b"}]), id="two-selectors"
        ),
        pytest.param(file_step(select=[{"hunk": 0}]), id="hunk-zero"),
        pytest.param(file_step(select=[{"all": False}]), id="all-false"),
        pytest.param(
            file_step(select=[{"add": "first", "follow": True}]),
            id="follow-not-a-number",
        ),
    ],
)
def test_malformed_plan_is_rejected(edited: Repo, plan: object) -> None:
    result = edited.slice_path("plan", "-", stdin=json.dumps(plan))

    assert result.code == INVALID
    assert edited.log() == ["base"]


@pytest.mark.parametrize("flags", [(), ("--dry-run",)], ids=["run", "dry-run"])
def test_plan_refuses_staged_changes_even_its_own(
    edited: Repo, flags: tuple[str, ...]
) -> None:
    edited.slice_path("stage", "f", "--add", "first")

    assert edited.plan(FIRST, flags=flags).code == CONFLICT
    assert edited.log() == ["base"]
    assert edited.staged("f") == f"first\n{MIDDLE}"


def test_later_commit_cannot_take_a_newline_an_earlier_one_needed(
    repo: Repo,
) -> None:
    repo.commit("base", f="old last line")
    repo.write("f", "old last line\nadded\n")

    result = repo.plan(
        ("add", {"f": [{"add": "added"}]}),
        ("fix", {"f": [{"add": "old last line"}]}),
    )

    assert result.code == INVALID
    assert repo.log() == ["base"]


# === Recovery ===


def test_failed_hook_keeps_earlier_commits_and_a_rerun_carries_on(
    edited: Repo,
) -> None:
    edited.pre_commit(REJECT_SECOND)

    failed = edited.plan(FIRST, SECOND)

    assert failed.code == GIT_FAILED
    assert edited.log() == ["base", "first"]
    assert edited.staged_changes() == []
    assert edited.read("f") == EDITED

    edited.drop_hook()
    resumed = edited.plan(FIRST, SECOND)

    assert resumed.code == OK, resumed.err
    assert edited.log() == ["base", "first", "second"]
    assert edited.committed("f") == EDITED


def test_rerunning_a_finished_plan_does_nothing(edited: Repo) -> None:
    edited.write("f", f"{EDITED}first again\n")
    plan = ("first", {"f": [{"lines": "1"}]})
    edited.plan(plan)

    assert edited.plan(plan).code == OK
    assert edited.log() == ["base", "first"]


def test_plan_runs_afresh_once_other_commits_follow(edited: Repo) -> None:
    edited.plan(FIRST, SECOND)
    edited.commit("other", f=MIDDLE)
    edited.write("f", EDITED)

    result = edited.plan(FIRST, SECOND)

    assert result.code == OK, result.err
    assert edited.log() == [
        "base",
        "first",
        "second",
        "other",
        "first",
        "second",
    ]


def test_fix_before_any_commit_landed_is_planned_afresh(edited: Repo) -> None:
    edited.pre_commit("! git diff --cached | grep -q '^+first$'")
    assert edited.plan(FIRST, SECOND).code == GIT_FAILED

    edited.write("f", f"first fixed\n{MIDDLE}second\n")
    result = edited.plan(FIRST, SECOND)

    assert result.code == OK, result.err
    assert edited.committed("f", "HEAD~1") == f"first fixed\n{MIDDLE}"


def test_fix_between_commits_needs_the_plan_abandoned(edited: Repo) -> None:
    edited.pre_commit(REJECT_SECOND)
    edited.plan(FIRST, SECOND)
    edited.write("f", f"first\n{MIDDLE}fixed second\n")
    rest = ("second", {"f": [{"add": "fixed second"}]})

    assert edited.plan(FIRST, SECOND).code == CONFLICT
    assert edited.log() == ["base", "first"]

    assert edited.plan(FIRST, SECOND, flags=("--abandon",)).code == OK
    assert edited.plan(rest).code == OK
    assert edited.committed("f") == f"first\n{MIDDLE}fixed second\n"


def test_hook_that_changes_the_commit_stops_the_plan(edited: Repo) -> None:
    edited.pre_commit("echo hooked >> f; git add f")

    assert edited.plan(FIRST, SECOND).code == CONFLICT
    assert edited.log() == ["base", "first"]


def wait_for_exit(pid: int) -> None:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.01)
    pytest.fail("the orphaned git commit is still running")


@pytest.fixture
def killed(edited: Repo, tmp_path: Path) -> Repo:
    """Return a repository where a plan died between staging and committing."""
    git_pid = tmp_path / "git-pid"
    edited.pre_commit(
        f'echo $PPID > "{git_pid}"\nkill -9 $(ps -o ppid= -p $PPID)\nexit 1'
    )
    assert edited.plan(FIRST, SECOND).code < 0
    wait_for_exit(int(git_pid.read_text(encoding="utf-8")))
    edited.drop_hook()
    assert edited.staged_changes() == ["M\tf"]
    return edited


def test_rerun_finishes_a_killed_plan(killed: Repo) -> None:
    result = killed.plan(FIRST, SECOND)

    assert result.code == OK, result.err
    assert killed.log() == ["base", "first", "second"]
    assert killed.committed("f", "HEAD~1") == f"first\n{MIDDLE}"
    assert killed.committed("f") == EDITED


def test_abandon_unstages_what_a_killed_plan_left(killed: Repo) -> None:
    assert killed.plan(FIRST, SECOND, flags=("--abandon",)).code == OK
    assert killed.log() == ["base"]
    assert killed.staged_changes() == []
    assert killed.read("f") == EDITED


def test_second_run_is_refused_while_a_plan_runs(
    edited: Repo, tmp_path: Path
) -> None:
    edited.write("other", "x\n")
    code = tmp_path / "code"
    edited.pre_commit(
        f'"{PYTHON}" "{SCRIPT}" stage other --all; echo $? > "{code}"'
    )

    result = edited.plan(FIRST)

    assert code.read_text(encoding="utf-8").strip() == str(CONFLICT)
    assert result.code == OK, result.err
    assert edited.git("show", "--name-only", "--format=").split() == ["f"]


# === Slicing patch files ===


def test_slice_output_applies_to_the_index(edited: Repo) -> None:
    edited.write("../in.patch", edited.git("diff"))

    result = edited.slice_path(
        "slice", "../in.patch", "../out.patch", "--hunk", "2"
    )
    edited.git("apply", "--cached", "../out.patch")

    assert result.code == OK, result.err
    assert edited.staged("f") == f"{MIDDLE}second\n"


@pytest.mark.parametrize(
    ("check", "code"),
    [("index", GIT_FAILED), ("worktree", OK), ("none", OK)],
)
def test_slice_checks_the_patch_against_the_chosen_target(
    edited: Repo, check: str, code: int
) -> None:
    patch = edited.git("diff")
    edited.git("add", "f")
    edited.write("f", MIDDLE)

    result = edited.slice_path(
        "slice", "-", "-", "--check", check, "--add", "first", stdin=patch
    )

    assert result.code == code, result.err


def test_slice_accepts_a_patch_without_context(edited: Repo) -> None:
    middle = MIDDLE.replace("middle 3\n", "changed\n")
    edited.write("f", f"first\n{middle}")
    patch = edited.git("diff", "-U0")

    sliced = edited.slice_path(
        "slice", "-", "-", "--add", "changed", "--block", stdin=patch
    )
    edited.git("apply", "--cached", "--unidiff-zero", stdin=sliced.out)

    assert sliced.code == OK, sliced.err
    assert edited.staged("f") == middle


def test_slice_gives_a_kept_last_line_its_newline(repo: Repo) -> None:
    repo.commit("base", f="a")
    repo.write("f", "x\nb\n")

    sliced = repo.slice_path(
        "slice", "-", "-", "--add", "b", stdin=repo.git("diff")
    )
    repo.git("apply", "--cached", stdin=sliced.out)

    assert repo.staged("f") == "a\nb\n"


def test_slice_keeps_the_rest_of_a_deleted_file(repo: Repo) -> None:
    repo.commit("base", f="one\ntwo\n")
    (repo.root / "f").unlink()

    sliced = repo.slice_path(
        "slice", "-", "-", "--del", "one", stdin=repo.git("diff")
    )
    repo.git("apply", "--cached", stdin=sliced.out)

    assert repo.staged("f") == "two\n"


def two_files(patch: str) -> str:
    return patch + patch


def cut_short(patch: str) -> str:
    return patch.rsplit("\n", 2)[0] + "\n"


@pytest.mark.parametrize("damage", [two_files, cut_short])
def test_slice_rejects_a_patch_it_cannot_read(
    edited: Repo, damage: Callable[[str], str]
) -> None:
    patch = damage(edited.git("diff"))

    result = edited.slice_path("slice", "-", "-", "--all", stdin=patch)

    assert (result.code, result.out) == (INVALID, "")


# === Any edit at all ===

# Derandomized, so CI fails only for a change in the script. Raise max_examples
# and drop derandomize to hunt for new cases.
ANY_EDIT = settings(
    max_examples=30, deadline=None, derandomize=True, database=None
)


@contextlib.contextmanager
def scratch_repo() -> Generator[Repo]:
    """Yield a repository of its own to each example that Hypothesis tries."""
    with tempfile.TemporaryDirectory() as folder:
        yield Repo(Path(folder) / "repo")


class Line(NamedTuple):
    """A line of an edit, and the plan's commit that takes it: 0 for none."""

    text: str
    kind: str
    commit: int


@st.composite
def edits(draw: st.DrawFn) -> list[Line]:
    """Return an edit that git can diff in only one way: all lines differ."""
    lines: list[Line] = []

    def add(kind: str, count: int) -> None:
        for _ in range(count):
            commit = 0 if kind == "keep" else draw(st.integers(0, 2))
            lines.append(Line(f"{kind}-{len(lines):03}", kind, commit))

    add("keep", draw(st.integers(0, 8)))
    for _ in range(draw(st.integers(1, 4))):
        add("old", draw(st.integers(0, 3)))
        add("new", draw(st.integers(0, 3)))
        add("keep", draw(st.integers(1, 8)))
    return lines


def content(lines: list[Line], after: int) -> str:
    """Return the file once the plan's first `after` commits have landed."""
    return "".join(
        f"{line.text}\n"
        for line in lines
        if line.kind == "keep"
        or (line.kind == "new") == (line.commit != 0 and line.commit <= after)
    )


@ANY_EDIT
@given(lines=edits())
def test_every_commit_of_a_plan_holds_exactly_its_lines(
    lines: list[Line],
) -> None:
    working = "".join(f"{line.text}\n" for line in lines if line.kind != "old")
    commits = sorted({line.commit for line in lines} - {0})
    plan: list[Commit] = [
        (
            f"commit {commit}",
            {
                "f": [
                    {"add" if line.kind == "new" else "del": line.text}
                    for line in lines
                    if line.commit == commit
                ]
            },
        )
        for commit in commits
    ]
    if not plan:
        return

    with scratch_repo() as repo:
        repo.commit("base", f=content(lines, after=0))
        repo.write("f", working)

        result = repo.plan(*plan)

        assert result.code == OK, result.err
        assert repo.log() == ["base", *(message for message, _ in plan)]
        for back, commit in enumerate(reversed(commits)):
            assert repo.committed("f", f"HEAD~{back}") == content(
                lines, after=commit
            )
        assert repo.read("f") == working
        assert repo.staged_changes() == []
