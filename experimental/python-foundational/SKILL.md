---
name: python-foundational
description: "Standards for readable, typed, tested Python. Use when writing, changing, refactoring or reviewing Python code, including small functions and scripts. Skip for questions about Python that don't need code."
license: MIT
metadata:
  author: ewhanhan
  internal: "true"
  version: '2026.12.27'
  source: Adapted from https://github.com/microsoft/hve-core/blob/main/.github/plugins/sdlc/skills/coding-standards/python-foundational/SKILL.md
---

# Python Foundational Coding Standards

Foundational Python excellence that every diff must satisfy.

If the project configures a formatter, linter or type checker, run it, follow its configuration and don't repeat its findings by hand; otherwise apply every item below yourself. Items that need a newer Python than the project supports don't apply.

Keep the names, parameters and return values that the request specifies or existing callers rely on, even where an item below says otherwise.

## 1. Readability & Style

- Use Python naming: `PascalCase` classes, `snake_case` functions/variables, `UPPER_SNAKE_CASE` constants, `_` private members.
- Group imports: stdlib → third-party → local (blank line between groups, no trailing whitespace).

## 2. Pythonic Idioms

- Prefer comprehensions for simple transforms; use explicit loops for complex logic/side-effects.
- Always use `with` or `async with` for files, locks and connections.
- Prefer `dataclass` / `NamedTuple` / `Enum` for data holders.
- Use `pathlib` over `os.path`.
- Create timezone-aware `datetime` values.
- Make optional and boolean parameters keyword-only.
- Never use mutable defaults, mutable class attributes, or `global`/`nonlocal` unless strictly required.

## 3. Function & Class Design

- Keep functions small and single-responsibility.
- Add docstrings to all public APIs (follow repo style), stating errors raised and side effects.
- Keep decisions in plain functions with no I/O or framework dependencies, called by a thin outer layer.
- Follow the codebase's class-member ordering (if defined).

## 4. Type Safety Foundations

- Add type hints to all functions, public module variables and class attributes.
- Use PEP 695 (3.12+) or `TypeVar` for generics.
- Avoid `Any`, and type pass-through wrappers with `ParamSpec`.
- Parse external input (requests, files, environment, model output, other services) into typed models where it enters.
- Inside that boundary, trust the types and don't validate or `None`-check them again.
- Keep transport and framework types (request, response, ORM row) out of domain function signatures.
- Prefer enums and tagged unions to strings and groups of related flags.
- End dispatch over a union or enum with `assert_never`.

## 5. Error Handling

- Raise specific exceptions, and never use bare `except:`.
- Catch only what you can handle, around the smallest block that can raise it.
- Catch `Exception` only to clean up and re-raise, or at a process, request or job boundary that logs it and reports failure.
- Never turn a failure into an empty or default value that looks like success; a deliberate fallback says so in its result.
- Retry only transient failures of idempotent operations, at one layer, with limited attempts, backoff and jitter.
- Chain the cause with `from` when you raise inside `except`.
- Provide context, expected state, and guidance in every exception.
- Give errors that callers act on their own type or fields, so nobody matches on message text.
- Log an error once, with its traceback, where it is handled, and don't log expected failures as errors.

## 6. Anti-Patterns to Avoid

- Never use `eval`, `exec`, `pickle` or unsafe YAML loading on untrusted data.
- Never hard-code secrets, and never log secrets or personal data.
- Parameterize queries, and pass subprocess arguments as a list without a shell.
- Treat paths, URLs and identifiers built from input as hostile.
- Never disable certificate verification.
- Use `secrets`, not `random`, for tokens.
- Don't use `assert` for runtime validation outside tests.

## 7. Maintainability

- Prefer self-documenting code; comments only for "why".
- Delete commented-out code.
- Use structured logging instead of `print` for diagnostics.
- Flag overly long/complex functions that resist testing.
- Make any suppression name its rule and say why.

## 8. Architectural Fit

- Align with existing patterns; do not re-implement shared functionality or bypass established layers.
- Place code in the correct module/package.

## 9. Design Principles

- Eliminate duplication: extract repeated logic into a shared helper so fixes propagate automatically.
- Prefer the simplest implementation that satisfies current requirements. Introduce abstractions only when a second concrete use case appears.
- Limit change breadth: every modified line should trace to the stated purpose of the change.
- Before flagging seemingly unused code, verify it is not a protocol implementation, framework hook, public API, or entry point invoked externally.
- Match solution complexity to problem complexity. A duplicated function warrants a shared helper, not an event-driven architecture.

## 10. Async & Concurrency

- Keep blocking I/O and CPU-heavy work off the event loop.
- Keep a reference to every task you create.
- Run related tasks in a `TaskGroup`, unless each one should finish even if another fails.
- Don't swallow `CancelledError`; clean up in `finally` and let it propagate.
- Bound every network wait with a timeout and every fan-out with a concurrency limit.
- Don't share mutable state between tasks, threads or requests without an owner or a lock.

## 11. Side Effects & Resources

- Make anything that can be retried idempotent.
- Define what a partial failure leaves behind, and group writes that must succeed together in a transaction.
- Give every client, connection and background task an owner that closes it.

## 12. Tests

- Give every behavior change a test that fails without it, including the failure path.
- Assert on what callers observe, and fake only the boundaries you don't control.
