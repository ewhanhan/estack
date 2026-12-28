#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["pydantic>=2.14.4"]
# ///
"""Score a repository's agentic legibility from repo-visible evidence."""

import argparse
import fnmatch
import json
import os
import re
import sys
from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, JsonValue, ValidationError

IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".next",
    ".nuxt",
    ".turbo",
    ".yarn",
    ".venv",
    ".pytest_cache",
    ".mypy_cache",
    "__pycache__",
    "node_modules",
    "vendor",
    "dist",
    "build",
    "coverage",
    "target",
    "out",
}

DOC_EXTENSIONS = {".md", ".mdx", ".rst", ".txt"}
GUIDE_DOC_NAMES = frozenset(
    {
        "readme.md",
        "readme.mdx",
        "contributing.md",
        "agents.md",
        "claude.md",
        "copilot-instructions.md",
    }
)
MAX_TEXT_SIZE = 250_000
MAX_EVIDENCE = 5
MAX_METRIC_SCORE = 3
ROOT_SCOPE = "."
AGENT_DOC_NAMES = {"agents.md", "claude.md", "copilot-instructions.md"}
ROOT_AGENT_DOC_PATHS = {"AGENTS.md", "CLAUDE.md", ".github/copilot-instructions.md"}
TASK_FILE_NAMES = {
    "makefile",
    "justfile",
    "taskfile.yml",
    "taskfile.yaml",
    "package.json",
}
TASK_FILE_SPELLINGS = frozenset(
    {
        "Makefile",
        "makefile",
        "justfile",
        "Justfile",
        "Taskfile.yml",
        "Taskfile.yaml",
        "package.json",
    }
)
MANIFEST_FILE_NAMES = {
    "package.json",
    "pyproject.toml",
    "cargo.toml",
    "go.mod",
    "gemfile",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "requirements.txt",
    "mix.exs",
}
MIN_SCOPE_SCORE = 3
STRONG_SCOPE_SCORE = 5
FULL_TASK_SURFACE = 5
PARTIAL_TASK_SURFACE = 3
STRONG_MAP_CUES = 3
README_MAP_CUES = 2
MIN_DOC_CROSS_LINKS = 3
MIN_DOCS_TREE_FILES = 3
SETUP_TASKS = frozenset({"setup", "bootstrap", "install", "dev", "start"})
VALIDATION_TASKS = frozenset({"test", "lint", "check", "ci"})
DOCS_DIR = Path("docs")
REPORT_NOTES = (
    "This score is limited to repo-visible evidence.",
    "Operational metrics such as CI reliability or debt tracking are intentionally excluded from the main score.",
    "Nested scopes may be auto-selected when the repository clearly routes work into one self-contained subsystem.",
)

type Score = Literal[0, 1, 2, 3]
type Confidence = Literal["high", "medium"]
type ScopeSelection = Literal[
    "explicit",
    "auto_single_nested_scope",
    "root_multiple_nested_scopes",
    "root_default",
]
type SignalKind = Literal[
    "agent_doc", "task_surface", "manifest", "scope_readme", "root_routes_here"
]
type UnreadReason = Literal["too_large", "unreadable", "unparsable"]

SIGNAL_WEIGHTS: dict[SignalKind, int] = {
    "agent_doc": 4,
    "task_surface": 2,
    "manifest": 2,
    "scope_readme": 1,
    "root_routes_here": 1,
}


class PackageManifest(BaseModel):
    """The part of a scanned repository's `package.json` that names its scripts."""

    scripts: dict[str, JsonValue] = {}


@dataclass(frozen=True, slots=True, kw_only=True)
class RepoContext:
    """What one walk of a repository found. Every scorer reads it, and none reads the disk."""

    relpaths: frozenset[str]

    doc_paths: tuple[str, ...]

    texts: Mapping[str, str]
    """The text of each file a scorer reads, keyed by its path from the walked root."""

    unread: Mapping[str, UnreadReason]
    """Files a scorer needs but whose content it cannot use, so scores treat them as empty."""

    task_surface: frozenset[str]

    task_surface_files: frozenset[str]

    entrypoint_files: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class Metric:
    """One metric's result, with the fields the scorecard's output expectations name."""

    score: Score
    confidence: Confidence
    evidence: list[str]
    gaps: str
    next_step: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ScopeCandidate:
    path: str
    signals: list[str]
    score: int


@dataclass(frozen=True, slots=True, kw_only=True)
class UnreadFile:
    path: str
    reason: UnreadReason


@dataclass(frozen=True, slots=True, kw_only=True)
class Report:
    repo: str
    evaluated_scope: str
    evaluated_root: str
    discovered_scopes: list[ScopeCandidate]
    scope_selection: ScopeSelection
    selected_metrics: list[str]
    available_metrics: list[str]
    score: int
    max_score: int
    score_percentage: int
    metrics: dict[str, Metric]
    quick_wins: list[str]
    unread_files: list[UnreadFile]
    notes: tuple[str, ...]


type Scorer = Callable[[RepoContext], Metric]


def rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def read_texts(
    files: Mapping[str, Path],
) -> tuple[dict[str, str], dict[str, UnreadReason]]:
    texts: dict[str, str] = {}
    unread: dict[str, UnreadReason] = {}
    for relpath, path in files.items():
        try:
            if path.stat().st_size > MAX_TEXT_SIZE:
                unread[relpath] = "too_large"
            else:
                texts[relpath] = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            unread[relpath] = "unreadable"
    return texts, unread


def is_decision_record(relpath: str) -> bool:
    lower = relpath.lower()
    return bool(
        re.search(r"(^|/)(adr|adrs|decisions?)(/|[-_])", lower)
    ) and lower.endswith((".md", ".mdx"))


def repo_path(scope: str, relpath: str) -> str:
    return relpath if scope == ROOT_SCOPE else f"{scope}/{relpath}"


def walk_repo(root: Path, scope: str, excludes: list[str]) -> dict[str, Path]:
    """Map each file under `scope` to its path from the scope.

    Exclude patterns match paths from the repository `root`, so both scans of a nested scope skip the same files.
    """
    scope_root = root / scope
    paths: dict[str, Path] = {}
    exclude_patterns = [
        pattern.strip("/") for pattern in excludes if pattern.strip("/")
    ]
    for dirpath, dirnames, filenames in os.walk(scope_root):
        current = Path(dirpath)
        dirnames[:] = [
            name
            for name in dirnames
            if name not in IGNORED_DIRS
            and not matches_exclude(
                repo_path(scope, rel(current / name, scope_root)), exclude_patterns
            )
        ]
        for filename in filenames:
            file_path = current / filename
            relpath = rel(file_path, scope_root)
            if matches_exclude(repo_path(scope, relpath), exclude_patterns):
                continue
            paths[relpath] = file_path
    return paths


def matches_exclude(relpath: str, patterns: list[str]) -> bool:
    if not patterns:
        return False
    for pattern in patterns:
        if relpath == pattern or relpath.startswith(pattern.rstrip("/") + "/"):
            return True
        if fnmatch.fnmatch(relpath, pattern):
            return True
    return False


def parse_make_targets(text: str) -> set[str]:
    targets = set()
    for line in text.splitlines():
        if line.startswith(("\t", " ")):
            continue
        match = re.match(r"^([A-Za-z0-9_.-]+):(?:\s|$)", line)
        if not match:
            continue
        target = match.group(1)
        if target.startswith("."):
            continue
        targets.add(target)
    return targets


def parse_just_targets(text: str) -> set[str]:
    targets = set()
    for line in text.splitlines():
        match = re.match(r"^([A-Za-z0-9_.-]+):(?:\s|$)", line)
        if match:
            targets.add(match.group(1))
    return targets


def parse_taskfile_targets(text: str) -> set[str]:
    targets = set()
    in_tasks = False
    for line in text.splitlines():
        if re.match(r"^tasks:\s*$", line):
            in_tasks = True
            continue
        if in_tasks and re.match(r"^[A-Za-z]", line):
            break
        if in_tasks:
            match = re.match(r"^\s{2,}([A-Za-z0-9_.-]+):\s*$", line)
            if match:
                targets.add(match.group(1))
    return targets


def normalize_scope(root: Path, scope: str) -> str:
    scope_path = (root / scope).resolve()
    try:
        relative = scope_path.relative_to(root)
    except ValueError as error:
        raise SystemExit(
            f"Scope path must stay inside the repository root: {scope}"
        ) from error

    normalized = relative.as_posix()
    return normalized or ROOT_SCOPE


def scope_candidates_for_path(path: Path) -> list[str]:
    return [Path(*path.parts[:index]).as_posix() for index in range(1, len(path.parts))]


def root_routes_to_scope(root_readme: str, scope: str) -> bool:
    return (
        f"{scope}/" in root_readme
        or f"`{scope}`" in root_readme
        or f"cd {scope}" in root_readme
    )


def discover_scopes(ctx: RepoContext) -> list[ScopeCandidate]:
    root_readme = (
        ctx.texts.get("README.md", "") or ctx.texts.get("README.mdx", "")
    ).lower()
    sources_by_scope: defaultdict[str, defaultdict[SignalKind, set[str]]] = defaultdict(
        lambda: defaultdict(set)
    )

    for relpath in ctx.relpaths:
        path = Path(relpath)
        direct_scope = path.parent.as_posix()
        if direct_scope == ROOT_SCOPE:
            continue

        filename = path.name.lower()
        if filename in AGENT_DOC_NAMES:
            sources_by_scope[direct_scope]["agent_doc"].add(path.name)
        if filename == "readme.md":
            sources_by_scope[direct_scope]["scope_readme"].add("README.md")

        for scope in scope_candidates_for_path(path):
            sources = sources_by_scope[scope]
            if filename in TASK_FILE_NAMES and relpath in ctx.task_surface_files:
                sources["task_surface"].add(path.name)
            if filename in MANIFEST_FILE_NAMES:
                sources["manifest"].add(path.name)

    for scope, sources in sources_by_scope.items():
        if root_routes_to_scope(root_readme, scope.lower()):
            sources["root_routes_here"].add("README.md")

    candidates = [
        ScopeCandidate(
            path=scope,
            signals=sorted(
                f"{kind}:{source}"
                for kind, names in sources.items()
                for source in names
            ),
            score=score,
        )
        for scope, sources in sources_by_scope.items()
        if (score := sum(SIGNAL_WEIGHTS[kind] for kind in sources)) >= MIN_SCOPE_SCORE
    ]
    return sorted(candidates, key=lambda candidate: (-candidate.score, candidate.path))


def choose_scope(
    ctx: RepoContext, explicit_scope: str | None
) -> tuple[str, list[ScopeCandidate], ScopeSelection]:
    discovered = discover_scopes(ctx)

    if explicit_scope:
        return explicit_scope, discovered, "explicit"

    top_level_agent_doc = any(path in ctx.relpaths for path in ROOT_AGENT_DOC_PATHS)
    strong_candidates = [
        candidate for candidate in discovered if candidate.score >= STRONG_SCOPE_SCORE
    ]
    if len(strong_candidates) == 1 and not top_level_agent_doc:
        return strong_candidates[0].path, discovered, "auto_single_nested_scope"

    if len(strong_candidates) > 1:
        return ROOT_SCOPE, discovered, "root_multiple_nested_scopes"

    return ROOT_SCOPE, discovered, "root_default"


def collect_context(root: Path, scope: str, excludes: list[str]) -> RepoContext:
    files = walk_repo(root, scope, excludes)
    doc_paths = [
        relpath
        for relpath, path in files.items()
        if path.suffix.lower() in DOC_EXTENSIONS
    ]
    task_files = [
        relpath for relpath, path in files.items() if path.name in TASK_FILE_SPELLINGS
    ]
    text_paths = {
        *(
            relpath
            for relpath in doc_paths
            if files[relpath].name.lower() in GUIDE_DOC_NAMES
            or relpath.startswith("docs/")
        ),
        *task_files,
        *filter(is_decision_record, files),
        *({"pyproject.toml"} & files.keys()),
    }
    texts, unread = read_texts({relpath: files[relpath] for relpath in text_paths})

    task_surface: set[str] = set()
    task_surface_files: set[str] = set()
    for relpath in task_files:
        text = texts.get(relpath, "")
        lower = relpath.lower()
        if lower.endswith("package.json"):
            if relpath in unread:
                continue
            try:
                manifest = PackageManifest.model_validate_json(text)
            except ValidationError:
                unread[relpath] = "unparsable"
                continue
            scripts = {name.strip() for name in manifest.scripts}
            task_surface.update(scripts)
            if scripts:
                task_surface_files.add(relpath)
        elif lower.endswith("makefile"):
            task_surface_files.add(relpath)
            task_surface.update(parse_make_targets(text))
        elif lower.endswith("justfile"):
            task_surface_files.add(relpath)
            task_surface.update(parse_just_targets(text))
        elif lower.endswith((".yml", ".yaml")):
            task_surface_files.add(relpath)
            task_surface.update(parse_taskfile_targets(text))

    return RepoContext(
        relpaths=frozenset(files),
        doc_paths=tuple(doc_paths),
        texts=texts,
        unread=unread,
        task_surface=frozenset(task_surface),
        task_surface_files=frozenset(task_surface_files),
        entrypoint_files=tuple(task_files),
    )


def score_bootstrap(ctx: RepoContext) -> Metric:
    relpaths = ctx.relpaths
    task_surface = {name.lower() for name in ctx.task_surface}
    declarative = sorted(
        path
        for path in relpaths
        if path
        in {
            "devcontainer.json",
            ".devcontainer/devcontainer.json",
            "docker-compose.yml",
            "docker-compose.yaml",
            "compose.yml",
            "compose.yaml",
            "flake.nix",
            "shell.nix",
            "mise.toml",
            ".tool-versions",
            "Brewfile",
        }
        or path.startswith(".devcontainer/")
    )
    runtime_pins = sorted(
        path
        for path in relpaths
        if path
        in {
            ".python-version",
            ".nvmrc",
            ".node-version",
            ".ruby-version",
            ".java-version",
        }
    )
    lockfiles = sorted(
        path
        for path in relpaths
        if Path(path).name
        in {
            "package-lock.json",
            "pnpm-lock.yaml",
            "yarn.lock",
            "poetry.lock",
            "Pipfile.lock",
            "uv.lock",
            "Cargo.lock",
            "go.sum",
            "Gemfile.lock",
        }
    )
    bootstrap_commands = sorted(
        name
        for name in task_surface
        if name in {"setup", "bootstrap", "install", "init", "dev", "up"}
    )
    categories = sum(
        bool(group)
        for group in (declarative, runtime_pins, lockfiles, bootstrap_commands)
    )
    evidence = (
        declarative
        + runtime_pins
        + lockfiles
        + [f"task:{name}" for name in bootstrap_commands]
    )

    if declarative and bootstrap_commands and (runtime_pins or lockfiles):
        return Metric(
            score=3,
            confidence="high",
            evidence=evidence,
            gaps="Little obvious setup debt from repo-visible signals.",
            next_step="Keep one canonical bootstrap command and keep manifests pinned.",
        )
    if categories > 1:
        return Metric(
            score=2,
            confidence="medium",
            evidence=evidence,
            gaps="Setup is partly declared, but the repo does not advertise one clearly dominant bootstrap path.",
            next_step="Add a canonical `setup` or `bootstrap` entrypoint and point docs at it.",
        )
    if categories == 1:
        return Metric(
            score=1,
            confidence="medium",
            evidence=evidence,
            gaps="Some setup signals exist, but an agent still has to infer too much about the environment.",
            next_step="Add declarative environment files or a single bootstrap command.",
        )
    return Metric(
        score=0,
        confidence="high",
        evidence=evidence,
        gaps="No strong repo-visible bootstrap path was found.",
        next_step="Declare the toolchain and local services in version control and expose a `setup` task.",
    )


def score_task_entrypoints(ctx: RepoContext) -> Metric:
    surface = {name.lower() for name in ctx.task_surface}
    files = ctx.entrypoint_files
    canonical = {
        "setup",
        "bootstrap",
        "install",
        "dev",
        "start",
        "build",
        "test",
        "lint",
        "format",
        "fmt",
        "check",
        "ci",
    }
    matched = sorted(name for name in surface if name in canonical)
    evidence = [*files, *(f"task:{name}" for name in matched)]

    has_setup = not SETUP_TASKS.isdisjoint(matched)
    has_validation = not VALIDATION_TASKS.isdisjoint(matched)
    has_build = "build" in matched

    if len(matched) >= FULL_TASK_SURFACE and has_setup and has_validation and has_build:
        return Metric(
            score=3,
            confidence="high",
            evidence=evidence,
            gaps="Common workflows appear to have stable entrypoints.",
            next_step="Keep entrypoint names consistent across docs and CI.",
        )
    if len(matched) >= PARTIAL_TASK_SURFACE:
        return Metric(
            score=2,
            confidence="high",
            evidence=evidence,
            gaps="Several common tasks are exposed, but the task surface is not yet complete.",
            next_step="Expose `setup`, `dev`, `test`, `lint`, and `build` through one canonical task layer.",
        )
    if files or matched:
        return Metric(
            score=1,
            confidence="medium",
            evidence=evidence,
            gaps="Some task entrypoints exist, but coverage is narrow or inconsistent.",
            next_step="Add a single command surface such as `make`, `just`, `task`, or package scripts for routine work.",
        )
    return Metric(
        score=0,
        confidence="high",
        evidence=evidence,
        gaps="No canonical task surface was detected.",
        next_step="Add repo-level entrypoints for setup, validation, and build tasks.",
    )


def score_validation_harness(ctx: RepoContext) -> Metric:
    relpaths = ctx.relpaths
    surface = {name.lower() for name in ctx.task_surface}
    test_dirs = sorted(
        path
        for path in relpaths
        if re.search(
            r"(^|/)(tests?|__tests__|spec|specs|integration|e2e|cypress|playwright|testdata|fixtures)(/|$)",
            path,
        )
    )
    test_configs = sorted(
        path
        for path in relpaths
        if fnmatch.fnmatch(Path(path).name, "pytest.ini")
        or fnmatch.fnmatch(Path(path).name, "tox.ini")
        or fnmatch.fnmatch(Path(path).name, "jest.config.*")
        or fnmatch.fnmatch(Path(path).name, "vitest.config.*")
        or fnmatch.fnmatch(Path(path).name, "playwright.config.*")
        or fnmatch.fnmatch(Path(path).name, "cypress.config.*")
    )
    test_commands = sorted(
        name
        for name in surface
        if name in {"test", "check", "ci", "smoke", "integration", "e2e"}
    )
    layered = any(
        part in path
        for path in test_dirs
        for part in ("integration", "e2e", "cypress", "playwright")
    )
    fixtures = any(
        part in path for path in test_dirs for part in ("fixtures", "testdata")
    )
    evidence = test_dirs + test_configs + [f"task:{name}" for name in test_commands]

    if (test_dirs or test_configs) and test_commands and (layered or fixtures):
        return Metric(
            score=3,
            confidence="high",
            evidence=evidence,
            gaps="The repo appears to support more than one validation layer or reusable test state.",
            next_step="Keep smoke or integration coverage aligned with the most common change types.",
        )
    if (test_dirs or test_configs) and test_commands:
        return Metric(
            score=2,
            confidence="high",
            evidence=evidence,
            gaps="The repo has a credible local validation path for ordinary changes.",
            next_step="Add smoke, integration, or e2e coverage for cross-cutting changes.",
        )
    if test_dirs or test_configs or test_commands:
        return Metric(
            score=1,
            confidence="medium",
            evidence=evidence,
            gaps="Some validation signals exist, but the harness looks narrow or hard to trust end-to-end.",
            next_step="Add a canonical `test` or `check` command and keep tests in predictable locations.",
        )
    return Metric(
        score=0,
        confidence="high",
        evidence=evidence,
        gaps="No meaningful local validation harness was detected.",
        next_step="Add a basic test or smoke-test path that an agent can run after changes.",
    )


def score_lint_format(ctx: RepoContext) -> Metric:
    relpaths = ctx.relpaths
    surface = {name.lower() for name in ctx.task_surface}
    lint_files = sorted(
        path
        for path in relpaths
        if Path(path).name
        in {
            ".eslintrc",
            ".eslintrc.js",
            ".eslintrc.cjs",
            ".eslintrc.json",
            ".eslintrc.yml",
            ".eslintrc.yaml",
            "eslint.config.js",
            "eslint.config.cjs",
            "eslint.config.mjs",
            ".golangci.yml",
            ".golangci.yaml",
            ".markdownlint.json",
            ".markdownlint.yaml",
            ".markdownlint.yml",
            "ruff.toml",
            ".ruff.toml",
        }
    )
    format_files = sorted(
        path
        for path in relpaths
        if Path(path).name
        in {
            ".prettierrc",
            ".prettierrc.json",
            ".prettierrc.yml",
            ".prettierrc.yaml",
            "prettier.config.js",
            "prettier.config.cjs",
            "rustfmt.toml",
            ".editorconfig",
        }
    )
    pyproject_text = ctx.texts.get("pyproject.toml", "")
    if any(
        token in pyproject_text
        for token in ("[tool.ruff", "[tool.black", "[tool.isort")
    ):
        lint_files.append("pyproject.toml")
    if any(token in pyproject_text for token in ("[tool.black", "[tool.ruff.format")):
        format_files.append("pyproject.toml")

    extra = [
        path
        for path in (".pre-commit-config.yaml", ".pre-commit-config.yml")
        if path in relpaths
    ]
    if any(path.startswith(".github/workflows/") for path in relpaths):
        extra.extend(
            sorted(path for path in relpaths if path.startswith(".github/workflows/"))[
                :2
            ]
        )

    lint_commands = sorted(
        name for name in surface if name in {"lint", "check", "typecheck"}
    )
    format_commands = sorted(name for name in surface if name in {"format", "fmt"})
    evidence = (
        lint_files
        + format_files
        + [f"task:{name}" for name in lint_commands + format_commands]
        + extra
    )

    if lint_files and format_files and (lint_commands or format_commands) and extra:
        return Metric(
            score=3,
            confidence="high",
            evidence=evidence,
            gaps="Static checks look integrated into the repository workflow.",
            next_step="Keep lint and format commands stable and easy to run locally.",
        )
    if (lint_files or format_files) and (lint_commands or format_commands):
        return Metric(
            score=2,
            confidence="high",
            evidence=evidence,
            gaps="The repo has usable lint or format gates, but enforcement signals are still modest.",
            next_step="Add both lint and format entrypoints and wire them into pre-commit or repo-local CI workflows.",
        )
    if lint_files or format_files or lint_commands or format_commands:
        return Metric(
            score=1,
            confidence="medium",
            evidence=evidence,
            gaps="Lint or format tooling exists, but the workflow is incomplete or weakly surfaced.",
            next_step="Expose `lint` and `format` commands through the canonical task surface.",
        )
    return Metric(
        score=0,
        confidence="high",
        evidence=evidence,
        gaps="No lint or format gates were detected.",
        next_step="Add at least one linter and formatter with explicit repo-level commands.",
    )


def score_agent_repo_map(ctx: RepoContext) -> Metric:
    relpaths = ctx.relpaths
    repo_wide_agent_docs = sorted(
        path for path in ROOT_AGENT_DOC_PATHS if path in relpaths
    )
    root_support_docs = [
        path for path in relpaths if path in {"CONTRIBUTING.md", "README.md"}
    ]
    nested_agent_docs = sorted(
        path
        for path in relpaths
        if path.count("/") >= 1 and Path(path).name.lower() in AGENT_DOC_NAMES
    )
    evidence = (
        repo_wide_agent_docs + sorted(root_support_docs)[:2] + nested_agent_docs[:2]
    )

    map_text = ""
    for candidate in (
        "AGENTS.md",
        "CLAUDE.md",
        ".github/copilot-instructions.md",
        "CONTRIBUTING.md",
        "README.md",
    ):
        if candidate in ctx.texts:
            map_text = ctx.texts[candidate]
            if map_text:
                break
    cues = sum(
        1
        for token in (
            "command",
            "setup",
            "docs",
            "architecture",
            "test",
            "constraint",
            "workflow",
        )
        if token in map_text.lower()
    )
    has_agent_doc = bool(repo_wide_agent_docs)
    has_nested_agent_doc = bool(nested_agent_docs)
    root_text = "\n".join(
        ctx.texts.get(path, "")
        for path in (
            "AGENTS.md",
            "CLAUDE.md",
            ".github/copilot-instructions.md",
            "CONTRIBUTING.md",
            "README.md",
        )
    ).lower()
    nested_guides_are_surfaced = any(
        nested_doc.lower() in root_text
        or root_routes_to_scope(root_text, Path(nested_doc).parent.as_posix().lower())
        for nested_doc in nested_agent_docs
    )

    tiers = (
        (
            has_agent_doc and cues >= STRONG_MAP_CUES,
            Metric(
                score=3,
                confidence="high",
                evidence=evidence,
                gaps="The repo includes a repo-wide navigation aid for agents with actionable cues.",
                next_step="Keep the repo map short and link outward to deeper docs instead of duplicating them.",
            ),
        ),
        (
            has_agent_doc,
            Metric(
                score=2,
                confidence="medium",
                evidence=evidence,
                gaps="A repo-wide agent guide exists, but it does not yet look like a crisp map of commands, docs, and constraints.",
                next_step="Tighten the top-level agent guide so it indexes the primary commands, docs, architecture, and validation paths.",
            ),
        ),
        (
            has_nested_agent_doc and nested_guides_are_surfaced,
            Metric(
                score=2,
                confidence="medium",
                evidence=evidence,
                gaps="The repo routes some work through nested scopes with subtree-only agent guidance, but the root still lacks a single repo-wide map.",
                next_step="Add a short top-level repo map that points to the nested scope guides and their primary commands.",
            ),
        ),
        (
            "README.md" in relpaths and cues >= README_MAP_CUES,
            Metric(
                score=1,
                confidence="medium",
                evidence=evidence,
                gaps="The root docs provide some navigation help, but they do not clearly distinguish repo-wide guidance from subtree-specific workflows.",
                next_step="Add an `AGENTS.md` or equivalent short index linking commands, docs, constraints, and nested scope guides.",
            ),
        ),
        (
            has_nested_agent_doc,
            Metric(
                score=1,
                confidence="medium",
                evidence=evidence,
                gaps="Nested agent guidance exists, but it is not surfaced clearly from the repository root.",
                next_step="Link the nested scope guides from the root README or add a short top-level AGENTS.md.",
            ),
        ),
        (
            bool(evidence),
            Metric(
                score=1,
                confidence="medium",
                evidence=evidence,
                gaps="Some onboarding docs exist, but the repo lacks a concise map optimized for agent navigation.",
                next_step="Write a short repo map that points to setup, validation, and architecture docs.",
            ),
        ),
        (
            True,
            Metric(
                score=0,
                confidence="high",
                evidence=evidence,
                gaps="No obvious repo map or contributor guide was detected.",
                next_step="Add `AGENTS.md` with the primary commands, docs, and navigation tips.",
            ),
        ),
    )
    return next(metric for applies, metric in tiers if applies)


def score_structured_docs(ctx: RepoContext) -> Metric:
    doc_paths = ctx.doc_paths
    docs_dir_files = sorted(path for path in doc_paths if path.startswith("docs/"))
    index_files = [
        path
        for path in docs_dir_files
        if Path(path).name.lower() in {"readme.md", "index.md"}
    ]
    cross_links = sum(
        len(re.findall(r"\[[^\]]+\]\((?!https?://)[^)]+\)", ctx.texts.get(path, "")))
        for path in docs_dir_files
    )
    evidence = sorted(index_files + docs_dir_files[:3])
    has_docs_tree = bool(docs_dir_files)
    has_docs_index = bool(index_files)
    has_cross_links = cross_links >= MIN_DOC_CROSS_LINKS
    has_depth = any(Path(path).parent != DOCS_DIR for path in docs_dir_files)

    if has_docs_tree and has_docs_index and has_depth and has_cross_links:
        return Metric(
            score=3,
            confidence="high",
            evidence=evidence,
            gaps="Documentation appears organized, indexed, and linked across topics.",
            next_step="Preserve the index and keep new docs inside the same structure.",
        )
    if has_docs_tree and has_docs_index and len(docs_dir_files) >= MIN_DOCS_TREE_FILES:
        return Metric(
            score=2,
            confidence="high",
            evidence=evidence,
            gaps="The repo has an indexed docs tree, but it is still fairly shallow or only lightly cross-linked.",
            next_step="Improve cross-links and add clearer sections for setup, architecture, and contributor flows.",
        )
    if has_docs_tree and len(docs_dir_files) >= MIN_DOCS_TREE_FILES:
        return Metric(
            score=1,
            confidence="medium",
            evidence=evidence,
            gaps="The repo has a shallow docs tree, but it lacks a clear index or stronger cross-links.",
            next_step="Add `docs/README.md` or `docs/index.md` and improve cross-links between the main setup, architecture, and contributor pages.",
        )
    if has_docs_tree:
        return Metric(
            score=1,
            confidence="medium",
            evidence=evidence,
            gaps="A docs directory exists, but it is still sparse or hard to navigate.",
            next_step="Add `docs/README.md` or `docs/index.md` and improve cross-links as the docs tree grows.",
        )
    if len(doc_paths) > 1:
        return Metric(
            score=1,
            confidence="medium",
            evidence=sorted(doc_paths[:3]),
            gaps="Some documentation exists, but the structure is shallow or scattered.",
            next_step="Group repo docs under `docs/` or add an index that links the important pages.",
        )
    return Metric(
        score=0,
        confidence="high",
        evidence=evidence,
        gaps="Very little structured documentation was found.",
        next_step="Add a `docs/` directory with an index page and a small set of core topics.",
    )


def score_decision_records(ctx: RepoContext) -> Metric:
    adr_files = sorted(filter(is_decision_record, ctx.relpaths))
    structured = 0
    supersession = 0
    for path in adr_files:
        lower = ctx.texts.get(path, "").lower()
        if all(token in lower for token in ("context", "decision")):
            structured += 1
        if "superseded by" in lower or "status" in lower:
            supersession += 1
    evidence = adr_files

    if len(adr_files) > 1 and structured > 1 and supersession >= 1:
        return Metric(
            score=3,
            confidence="high",
            evidence=evidence,
            gaps="The repo appears to keep structured, evolving decision records in version control.",
            next_step="Keep ADR status and supersession links current as decisions change.",
        )
    if len(adr_files) > 1:
        return Metric(
            score=2,
            confidence="high",
            evidence=evidence,
            gaps="There is a dedicated decision-record trail, but it looks lightly structured.",
            next_step="Standardize ADR headings such as Context, Decision, Consequences, and Status.",
        )
    if adr_files:
        return Metric(
            score=1,
            confidence="medium",
            evidence=evidence,
            gaps="A decision-record artifact exists, but the practice looks narrow or inconsistent.",
            next_step="Create a dedicated `docs/adr/` or `docs/decisions/` directory and use it consistently.",
        )
    return Metric(
        score=0,
        confidence="high",
        evidence=evidence,
        gaps="No decision-record artifacts were detected.",
        next_step="Start recording major architecture and workflow decisions in ADRs.",
    )


METRIC_SCORERS: dict[str, Scorer] = {
    "bootstrap_self_sufficiency": score_bootstrap,
    "task_entrypoints": score_task_entrypoints,
    "validation_harness": score_validation_harness,
    "lint_format_gates": score_lint_format,
    "agent_repo_map": score_agent_repo_map,
    "structured_docs": score_structured_docs,
    "decision_records": score_decision_records,
}


def normalize_metric_names(raw_metrics: list[str]) -> list[str]:
    if not raw_metrics:
        return list(METRIC_SCORERS)

    names: list[str] = []
    seen = set()
    for item in raw_metrics:
        for token in item.split(","):
            name = token.strip()
            if not name:
                continue
            if name not in METRIC_SCORERS:
                valid = ", ".join(METRIC_SCORERS)
                raise SystemExit(f"Unknown metric '{name}'. Valid metrics: {valid}")
            if name not in seen:
                seen.add(name)
                names.append(name)
    return names


def build_report(
    root: Path, excludes: list[str], selected_metrics: list[str], scope: str | None
) -> Report:
    root_ctx = collect_context(root, ROOT_SCOPE, excludes)
    evaluated_scope, discovered_scopes, scope_selection = choose_scope(root_ctx, scope)
    unread = dict(root_ctx.unread)
    if evaluated_scope == ROOT_SCOPE:
        target_root, ctx = root, root_ctx
    else:
        target_root = (root / evaluated_scope).resolve()
        ctx = collect_context(root, evaluated_scope, excludes)
        unread |= {
            repo_path(evaluated_scope, path): reason
            for path, reason in ctx.unread.items()
        }

    metrics: dict[str, Metric] = {}
    for name in selected_metrics:
        metric = METRIC_SCORERS[name](ctx)
        metrics[name] = replace(
            metric, evidence=list(dict.fromkeys(metric.evidence))[:MAX_EVIDENCE]
        )

    total = sum(metric.score for metric in metrics.values())
    max_score = len(metrics) * MAX_METRIC_SCORE
    priorities = sorted(metrics.items(), key=lambda item: (item[1].score, item[0]))
    return Report(
        repo=str(root),
        evaluated_scope=evaluated_scope,
        evaluated_root=str(target_root),
        discovered_scopes=discovered_scopes,
        scope_selection=scope_selection,
        selected_metrics=selected_metrics,
        available_metrics=list(METRIC_SCORERS),
        score=total,
        max_score=max_score,
        score_percentage=round((total / max_score) * 100) if max_score else 0,
        metrics=metrics,
        quick_wins=[f"{name}: {metric.next_step}" for name, metric in priorities[:3]],
        unread_files=[
            UnreadFile(path=path, reason=reason)
            for path, reason in sorted(unread.items())
        ],
        notes=REPORT_NOTES,
    )


def to_markdown(report: Report) -> str:
    lines = [
        "# Agentic Legibility Scorecard",
        "",
        f"- Repository: `{report.repo}`",
        f"- Evaluated scope: `{report.evaluated_scope}`",
        f"- Score: **{report.score}/{report.max_score}** ({report.score_percentage}%)",
        "",
        "## Scope Discovery",
        "",
    ]
    if report.discovered_scopes:
        for scope in report.discovered_scopes:
            signals = ", ".join(f"`{item}`" for item in scope.signals)
            lines.append(f"- `{scope.path}` ({scope.score}): {signals}")
    else:
        lines.append("- No nested scoring scopes discovered.")
    lines.extend(
        [
            "",
            "## Metrics",
            "",
            "| Metric | Score | Confidence | Evidence | Gap | Next step |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for name, metric in report.metrics.items():
        evidence = (
            "<br>".join(f"`{item}`" for item in metric.evidence)
            if metric.evidence
            else "-"
        )
        gap = metric.gaps.replace("|", "\\|")
        next_step = metric.next_step.replace("|", "\\|")
        lines.append(
            f"| `{name}` | {metric.score}/{MAX_METRIC_SCORE} | {metric.confidence} | {evidence} | {gap} | {next_step} |"
        )
    lines.extend(["", "## Quick Wins", ""])
    lines.extend(f"- {item}" for item in report.quick_wins)
    if report.unread_files:
        lines.extend(["", "## Unread Files", ""])
        lines.extend(f"- `{item.path}`: {item.reason}" for item in report.unread_files)
    lines.extend(["", "## Notes", ""])
    lines.extend(f"- {note}" for note in report.notes)
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "repo", nargs="?", default=".", help="Repository root to score."
    )
    parser.add_argument(
        "--format", choices=("json", "markdown"), default="json", help="Output format."
    )
    parser.add_argument(
        "--metric",
        action="append",
        default=[],
        help="Metric name to score. Repeat or pass a comma-separated list. Defaults to all metrics.",
    )
    parser.add_argument(
        "--list-metrics",
        action="store_true",
        help="Print the available metric names and exit.",
    )
    parser.add_argument(
        "--list-scopes",
        action="store_true",
        help="Print discovered scoring scopes and exit.",
    )
    parser.add_argument(
        "--scope",
        help="Relative path to a nested scope to score instead of allowing auto-selection.",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Path or glob to exclude, relative to the repository root even with --scope. Repeat as needed.",
    )
    args = parser.parse_args()
    if args.list_metrics:
        sys.stdout.writelines(f"{name}\n" for name in METRIC_SCORERS)
        return 0

    root = Path(args.repo).resolve()
    if not root.exists() or not root.is_dir():
        raise SystemExit(
            f"Repository path does not exist or is not a directory: {root}"
        )

    normalized_scope = None
    if args.scope:
        normalized_scope = normalize_scope(root, args.scope)
        scope_path = (root / normalized_scope).resolve()
        if not scope_path.exists() or not scope_path.is_dir():
            raise SystemExit(
                f"Scope path does not exist or is not a directory: {scope_path}"
            )

    if args.list_scopes:
        root_ctx = collect_context(root, ROOT_SCOPE, args.exclude)
        sys.stderr.writelines(
            f"Not read ({reason}): {path}\n"
            for path, reason in sorted(root_ctx.unread.items())
        )
        scopes = discover_scopes(root_ctx)
        sys.stdout.write(
            json.dumps([asdict(scope) for scope in scopes], indent=2, sort_keys=True)
            + "\n"
        )
        return 0

    selected_metrics = normalize_metric_names(args.metric)
    report = build_report(root, args.exclude, selected_metrics, normalized_scope)
    if args.format == "json":
        sys.stdout.write(json.dumps(asdict(report), indent=2, sort_keys=True) + "\n")
    else:
        sys.stdout.write(to_markdown(report) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
