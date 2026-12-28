# Write paste-ready comments

Write one self-contained comment per issue. Start with the label and `path:line-range` when known. State the observed behavior, why it matters and the smallest useful next step. Give the author room to choose between sound fixes. A draft is not permission to post it.

Be kind and direct about the code. If the author disagrees, reconsider the evidence. When an explanation would help future readers, ask for clearer code or a comment explaining why, rather than an explanation that lives only in the review thread.

## Labels

Use **Blocking**, **Optional**, **Nit**, **FYI** or **Praise**. When the team uses [Conventional Comments](https://conventionalcomments.org/), start each comment with the corresponding prefix instead of the label:

- **Blocking:** `issue (blocking):`
- **Optional:** `suggestion (non-blocking):` or `suggestion (test,non-blocking):` for an optional test
- **Nit:** `nitpick (non-blocking):`
- **FYI:** `note:` (never blocking)
- **Praise:** `praise:`

## Examples

### Optional simplification

**Avoid:** “Why did you use threads here? Obviously this should be single-threaded.”

```markdown
**Optional · `report.py:48-54`**

Each submission waits for the previous result, so these tasks still run in sequence. Could we use a simple loop and drop the thread pool?
```

### Blocking issue with a GitHub suggestion

For a small, verified GitHub fix, append a fenced `suggestion` block containing only the replacement for the selected lines. Preserve indentation. Skip the block if the replacement range or exact code is unknown.

````markdown
issue (blocking): `checkout.py:17`

The free-shipping threshold includes orders of exactly $50 (`policy.md:6`). The strict comparison charges shipping on a $50 order. Include the boundary:

```suggestion
    return subtotal >= 50
```
````

### Optional test

```markdown
suggestion (test,non-blocking): `tests/receipt.py:23`

Could we add a case for a missing nickname? The receipt already falls back to the full name, and a test would protect that behavior.
```
