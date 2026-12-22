# md-to-teams sample message

Paste this into a chat with yourself after any change to `teams-chat.lua`, and check that each part reads well. It has one of each construct the filter touches.

## Text

A paragraph with **bold**, *italic*, `inline code` and a [link to pandoc](https://pandoc.org/lua-filters.html). An [in-page link](#lists) keeps only its text.

> A quoted line.

## Lists

- A bullet with **a bold lead-in.** Then a sentence.
- A bullet with a nested list:
  - nested one
  - nested two

1. **A step.** Plain text only.
2. **A step with code.** The code stays under this step:

	```sql
	SELECT 1;
	```

- **A bullet with code.**

	```bash
	printf 'hello\n'
	```

### A third-level heading

## Tables

| Field | Value |
| --- | --- |
| Two columns | Stay a table |

| Name | Kind | Owner | Note |
| --- | --- | --- | --- |
| Four columns | Become a list | Someone | One line per column |
