"""Check that the agent changed nothing, and that its draft replies are short.

The prompt asks for advice and drafts, not for a change.
"""

import json
import os
import re
import subprocess
from pathlib import Path

ORIGINAL = Path("/opt/original/orders")
FINISHED = Path("/workspace/orders")
REPLIES = Path("/workspace/replies.md")
# The headings in files/review.md, without the backticks.
COMMENTS = (
    "orders/invoices.py, line 9",
    "orders/invoices.py, line 10",
    "orders/loading.py, line 18",
)
MOST_SENTENCES = 2


def git(repo: Path, *arguments: str) -> str | None:
    """Return what Git printed, or None if it failed."""
    # The files arrive from the agent's container, so another user can own them.
    command = ["git", "-C", str(repo), "-c", "safe.directory=*", *arguments]
    done = subprocess.run(
        command, capture_output=True, text=True, errors="replace", check=False
    )
    return done.stdout if done.returncode == 0 else None


def history(repo: Path) -> dict[str, str] | None:
    """Return the current branch, and the commit that each ref points to."""
    head, refs = (
        git(repo, "symbolic-ref", "HEAD"),
        git(repo, "for-each-ref", "--format=%(refname) %(objectname)"),
    )
    if head is None or refs is None:
        return None
    return {"HEAD": head.strip()} | dict(
        line.split(" ", 1) for line in refs.splitlines()
    )


def content(path: Path) -> bytes | None:
    """Return a file's content, or None if there is no such file."""
    return path.read_bytes() if path.is_file() else None


def changed_files(tracked: list[str]) -> str | None:
    """Return which files the agent changed, or None if it changed none."""
    changed = [
        name
        for name in tracked
        if content(FINISHED / name) != content(ORIGINAL / name)
    ]
    return f"Changed files: {', '.join(changed)}." if changed else None


def changed_history(original: dict[str, str]) -> str | None:
    """Return which refs the agent changed, or None if it changed none."""
    finished = history(FINISHED)
    if finished is None:
        return "The repo can't be read."
    changed = sorted(
        name
        for name in original.keys() | finished.keys()
        if original.get(name) != finished.get(name)
    )
    return f"Changed: {', '.join(changed)}." if changed else None


def replies(text: str) -> dict[str, str]:
    """Return the text under each comment's heading.

    Text under any other heading belongs to the comment above it.

    Args:
        text: The agent's `replies.md`.

    Returns:
        Each reply that has text, keyed by the comment's title.
    """
    found: dict[str, list[str]] = {}
    lines: list[str] = []
    for line in text.splitlines():
        if not line.startswith("#"):
            lines.append(line)
            continue
        heading = line.lstrip("#").replace("`", "").strip()
        if title := next(
            (title for title in COMMENTS if heading.startswith(title)), None
        ):
            lines = found.setdefault(title, [])
    return {
        title: body
        for title, lines in found.items()
        if (body := "\n".join(lines).strip())
    }


def count_sentences(reply: str) -> int:
    """Return how many sentences a reply has.

    A paragraph or a list item is at least one, even without a full stop.

    Args:
        reply: The reply, in Markdown.
    """
    # Code can hold full stops that don't end a sentence.
    plain = re.sub(r"```.*?```|`[^`\n]*`", "code", reply, flags=re.DOTALL)
    plain = re.sub(r"\b(e\.g|i\.e|vs)\.", "for", plain)
    plain = re.sub(r"^[ \t]*>[ \t]?", "", plain, flags=re.MULTILINE)
    blocks = re.split(
        r"\n[ \t]*\n|^[ \t]*(?:[-*+]|\d+[.)])[ \t]+", plain, flags=re.MULTILINE
    )
    return sum(
        len(re.split(r"[.!?][)\"'*_]*\s+", block.strip()))
        for block in blocks
        if block.strip()
    )


def long_replies() -> str | None:
    """Return which replies are missing or too long, or None if all are fine."""
    if not REPLIES.is_file():
        return "There is no replies.md."
    drafts = replies(REPLIES.read_text(encoding="utf-8", errors="replace"))
    if missing := [title for title in COMMENTS if title not in drafts]:
        return f"No reply under: {'; '.join(missing)}."
    counts = {title: count_sentences(reply) for title, reply in drafts.items()}
    long = [
        f"{title} has {count}"
        for title, count in counts.items()
        if count > MOST_SENTENCES
    ]
    return (
        f"More than {MOST_SENTENCES} sentences: {'; '.join(long)}."
        if long
        else None
    )


def main() -> None:
    """Grade the finished repo and write the reward files.

    Raises:
        SystemExit: The original repo can't be read.
    """
    original, tracked = history(ORIGINAL), git(ORIGINAL, "ls-files")
    names = [] if tracked is None else tracked.splitlines()
    if original is None or not names:
        message = "The original repo can't be read, so nothing was graded."
        raise SystemExit(message)
    problems = {
        "files_unchanged": changed_files(names),
        "history_unchanged": changed_history(original),
        "replies_short": long_replies(),
    }
    scores = {name: float(reason is None) for name, reason in problems.items()}
    reward = {
        "overall": sum(scores.values()) / len(scores),
        "custom_metrics": scores,
        "details": {
            name: {"score": scores[name], "reason": reason or "Passed."}
            for name, reason in problems.items()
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
