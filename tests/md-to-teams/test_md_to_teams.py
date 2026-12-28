"""Behaviour of `md-to-teams` through its command line.

Run with `uv run --locked pytest tests/md-to-teams`. Stand-ins take the place of
pandoc and copy-for-teams, so the tests never touch the clipboard and also run
where neither tool works.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple, cast

import pytest

SCRIPTS = Path(__file__).parents[2] / "skills" / "md-to-teams" / "scripts"

# People run the script with python3, which is 3.9 on macOS.
PYTHON = os.environ.get("SCRIPT_PYTHON", "/usr/bin/python3")

# The exit codes that `md-to-teams --help` promises.
OK, BAD_INPUT, NO_TOOL, PANDOC_FAILED, BAD_FOR_TEAMS, COPY_FAILED = (
    0,
    2,
    3,
    4,
    5,
    6,
)

# The size that `md-to-teams` says Microsoft recommends, in bytes of UTF-16.
MOST_BYTES = 80_000

FAKE_PANDOC = f"""#!{sys.executable}
import os, pathlib, sys
sys.stdin.read()
kind = next(a for a in sys.argv if a.startswith("--to=")).removeprefix("--to=")
sys.stdout.write((pathlib.Path(__file__).parent / kind).read_text("utf-8"))
sys.stderr.write(os.environ.get("PANDOC_SAYS", ""))
sys.exit(int(os.environ.get("PANDOC_EXIT", "0")))
"""

FAKE_COPY = f"""#!{sys.executable}
import json, os, pathlib, sys
html, text, *pasteboard = sys.argv[1:]
copied = {{
    "html": pathlib.Path(html).read_text("utf-8"),
    "text": pathlib.Path(text).read_text("utf-8"),
    "pasteboard": pasteboard,
}}
pathlib.Path(__file__).with_name("copied.json").write_text(json.dumps(copied))
print(os.environ.get("COPY_SAYS", '{{"links": 2}}'))
sys.exit(int(os.environ.get("COPY_EXIT", "0")))
"""


class Result(NamedTuple):
    """How a run of the script ended."""

    code: int
    out: str
    err: str


class Desk:
    """A copy of the script next to stand-ins for the tools it runs."""

    def __init__(self, root: Path) -> None:
        """Set up a script whose pandoc makes a message Teams shows well."""
        self.root = root
        self.scripts = root / "scripts"
        self.tools = root / "tools"
        self.scripts.mkdir()
        self.tools.mkdir()
        shutil.copy(SCRIPTS / "md-to-teams", self.scripts)
        shutil.copy(SCRIPTS / "teams-chat.lua", self.scripts)
        self.install(self.scripts / "copy-for-teams", FAKE_COPY)
        self.install(self.tools / "pandoc", FAKE_PANDOC)
        self.message = root / "message.md"
        self.message.write_text("Hello\n", encoding="utf-8")
        self.converts_to("<p>Hello</p>\n", "Hello\n")

    @staticmethod
    def install(path: Path, script: str) -> None:
        """Write a script that can be run."""
        path.write_text(script, encoding="utf-8")
        path.chmod(0o755)

    def converts_to(self, html: str, text: str = "Hello\n") -> None:
        """Set what pandoc makes of any message."""
        (self.tools / "html").write_text(html, encoding="utf-8")
        (self.tools / "plain").write_text(text, encoding="utf-8")

    def run(
        self,
        *args: object,
        stdin: str = "",
        path: str | None = None,
        **env: str,
    ) -> Result:
        """Return how a run on the message, or on other arguments, ended."""
        done = subprocess.run(
            [
                PYTHON,
                self.scripts / "md-to-teams",
                *map(str, args or [self.message]),
            ],
            env={
                **os.environ,
                "PATH": str(self.tools) if path is None else path,
                **env,
            },
            input=stdin,
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
        return Result(done.returncode, done.stdout, done.stderr)

    def copied(self) -> dict[str, object] | None:
        """Return what reached the clipboard tool, or None if nothing did."""
        record = self.scripts / "copied.json"
        if not record.exists():
            return None
        return cast("dict[str, object]", json.loads(record.read_text("utf-8")))


@pytest.fixture
def desk(tmp_path: Path) -> Desk:
    return Desk(tmp_path)


def test_message_is_copied_as_html_and_as_text(desk: Desk) -> None:
    result = desk.run()

    assert result.code == OK, result.err
    assert desk.copied() == {
        "html": "<p>Hello</p>\n",
        "text": "Hello\n",
        "pasteboard": [],
    }
    assert "the clipboard: 2 link(s)" in result.out


def test_test_run_leaves_the_clipboard_alone(desk: Desk) -> None:
    result = desk.run(desk.message, "--test")

    copied = desk.copied()
    assert copied is not None
    assert copied["pasteboard"] == ["md-to-teams-test"]
    assert "your clipboard is unchanged" in result.out


def test_dash_reads_standard_input(desk: Desk) -> None:
    assert desk.run("-", stdin="Hello\n").code == OK
    assert desk.copied() is not None


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(None, id="missing"),
        pytest.param(b" \n\t\n", id="blank"),
        pytest.param(b"caf\xe9", id="not-utf8"),
    ],
)
def test_file_without_readable_text_is_bad_input(
    desk: Desk, content: bytes | None
) -> None:
    desk.message.unlink()
    if content is not None:
        desk.message.write_bytes(content)

    assert desk.run().code == BAD_INPUT
    assert desk.copied() is None


def test_blank_standard_input_is_bad_input(desk: Desk) -> None:
    assert desk.run("-", stdin="\n").code == BAD_INPUT


def test_missing_pandoc_is_reported(desk: Desk) -> None:
    result = desk.run(path=str(desk.root))

    assert result.code == NO_TOOL
    assert "brew install pandoc" in result.err


@pytest.mark.parametrize("name", ["copy-for-teams", "teams-chat.lua"])
def test_missing_part_of_the_skill_is_reported(desk: Desk, name: str) -> None:
    (desk.scripts / name).unlink()

    result = desk.run()

    assert result.code == NO_TOOL
    assert name in result.err


def test_pandoc_failure_is_passed_on(desk: Desk) -> None:
    result = desk.run(PANDOC_EXIT="64", PANDOC_SAYS="bad filter")

    assert result.code == PANDOC_FAILED
    assert "bad filter" in result.err
    assert desk.copied() is None


@pytest.mark.parametrize(
    ("html", "problem"),
    [
        pytest.param("<h2>Big <b>news</b></h2>", "'Big news'", id="heading"),
        pytest.param(
            "<ul><li>x<pre><code>run me</code></pre></li></ul>",
            "'run me'",
            id="code-in-a-list",
        ),
        pytest.param('<p><a href="#top">up</a></p>', "'#top'", id="page-link"),
        pytest.param(
            "<table><tr><th>a</th><th>b</th><th>c</th></tr></table>",
            "3 columns",
            id="wide-table",
        ),
    ],
)
def test_what_teams_breaks_is_named_and_not_copied(
    desk: Desk, html: str, problem: str
) -> None:
    desk.converts_to(html)

    result = desk.run()

    assert result.code == BAD_FOR_TEAMS
    assert "1 problem(s)" in result.err
    assert problem in result.err
    assert desk.copied() is None


@pytest.mark.parametrize(
    "html",
    [
        pytest.param("<ul><li>x</li></ul><pre>run</pre>", id="code-after-list"),
        pytest.param(
            '<p><a href="https://example.com/#top">x</a><a>y</a></p>',
            id="web-link",
        ),
        pytest.param(
            "<table><tr><td>a</td><td>b</td></tr><tr><td>c</td><td>d</td></tr></table>",
            id="two-columns",
        ),
        pytest.param(
            "<ul><li>a<br>b<img></li></ul><pre>x</pre>", id="void-tags"
        ),
    ],
)
def test_what_teams_shows_well_is_copied(desk: Desk, html: str) -> None:
    desk.converts_to(html)

    result = desk.run()

    assert result.code == OK, result.err


def test_every_problem_is_listed_in_one_run(desk: Desk) -> None:
    desk.converts_to('<h1>One</h1><h3>Two</h3><a href="#x">x</a>', " \n")

    result = desk.run()

    assert "4 problem(s)" in result.err
    for part in ("'One'", "'Two'", "'#x'", "plain-text version is empty"):
        assert part in result.err


def test_long_heading_is_cut_in_the_message(desk: Desk) -> None:
    desk.converts_to(f"<h1>{'a' * 60}</h1><h1>{'b' * 61}</h1>")

    result = desk.run()

    assert f"'{'a' * 60}'" in result.err
    assert f"'{'b' * 57}...'" in result.err


@pytest.mark.parametrize(
    ("extra", "code"), [(0, OK), (1, BAD_FOR_TEAMS)], ids=["at", "over"]
)
def test_size_limit_counts_utf16(desk: Desk, extra: int, code: int) -> None:
    # Each of these is one character in Python and four bytes in UTF-16.
    desk.converts_to("\N{PARTY POPPER}" * (MOST_BYTES // 4 + extra))

    assert desk.run().code == code


@pytest.mark.parametrize(
    "env",
    [
        pytest.param({"COPY_EXIT": "1"}, id="failed"),
        pytest.param({"COPY_SAYS": "done"}, id="not-json"),
        pytest.param({"COPY_SAYS": "[]"}, id="not-an-object"),
        pytest.param({"COPY_SAYS": "{}"}, id="no-link-count"),
    ],
)
def test_clipboard_tool_that_does_not_confirm_is_a_failure(
    desk: Desk, env: dict[str, str]
) -> None:
    assert desk.run(**env).code == COPY_FAILED


def test_out_keeps_both_versions_named_after_the_message(desk: Desk) -> None:
    kept = desk.root / "new" / "folder"

    result = desk.run(desk.message, "--out", kept)

    assert result.code == OK, result.err
    assert (kept / "message.html").read_text("utf-8") == "<p>Hello</p>\n"
    assert (kept / "message.txt").read_text("utf-8") == "Hello\n"


def test_out_that_is_a_file_is_bad_input(desk: Desk) -> None:
    assert desk.run(desk.message, "--out", desk.message).code == BAD_INPUT
    assert desk.copied() is None


@pytest.mark.skipif(shutil.which("pandoc") is None, reason="needs pandoc")
def test_real_pandoc_turns_a_markdown_heading_into_text_teams_shows(
    desk: Desk,
) -> None:
    desk.message.write_text("# News\n\nHello\n", encoding="utf-8")

    result = desk.run(path=os.environ["PATH"])

    assert result.code == OK, result.err
    copied = desk.copied()
    assert copied is not None
    assert "<strong>News</strong>" in str(copied["html"])
