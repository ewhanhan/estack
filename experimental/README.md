# Experimental skills

These skills are still being tried out. They can change, move to `skills/`, or go away without notice.

They are opt-in. `estack-pack`, `skills add --skill '*'`, and the devDependency channel all leave them out.

```bash
claude plugin install estack-experimental@estack --scope project   # all of them
npx skills add ewhanhan/estack --skill <name>                      # one
```

The Claude Code command needs the estack marketplace. The [main README](https://github.com/ewhanhan/estack#install) shows how to add it.

When a skill becomes stable, it moves to the `estack` plugin, and its prefix changes from `estack-experimental:` to `estack:`.
