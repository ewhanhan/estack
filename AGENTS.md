<!--VITE PLUS START-->

# Using Vite+, the Unified Toolchain for the Web

This project is using Vite+, a unified toolchain built on top of Vite, Rolldown, Vitest, tsdown, Oxlint, Oxfmt, and Vite Task. Vite+ wraps runtime management, package management, and frontend tooling in a single global CLI called `vp`. Vite+ is distinct from Vite, and it invokes Vite through `vp dev` and `vp build`. Run `vp help` to print a list of commands and `vp <command> --help` for information about a specific command.

Docs are local at `node_modules/vite-plus/docs` or online at https://viteplus.dev/guide/.

## Built-in Commands vs Scripts

`vp <name>` runs a built-in command. `vp run <name>` runs a `package.json` script or a `vite.config.ts` task. Scripts cannot overwrite built-ins, so `vp dev` and `vp run dev` may do different things. Check `package.json` and `vite.config.ts` first, and run `vp run <name>` when the project defines a script or task with that name.

## Imports

Import `defineConfig` from `vite-plus` in `vite.config.ts`. Import test APIs (`describe`, `it`/`test`, `expect`, `vi`, hooks) from `vite-plus/test`, not from `vitest` or `@jest/globals`. A single `vite-plus` install provides them; `vp test` resolves its bundled Vitest 5 even if `vitest` is not in `package.json`, so run `tsc` and `vp lint` to catch leftover `vitest` imports that npm hoisting masks.

- Keep test configuration in the `test` block of `vite.config.ts` and remove `vitest.config.*` — Vitest loads `vitest.config.*` before `vite.config.ts` and ignores `test` settings in `vite.config.ts` while it exists.
- Custom matchers (`expect.extend`): declare methods directly on `interface Matchers<R extends void | Promise<void> = void | Promise<void>, T = unknown>` inside `declare module 'vite-plus/test'` with `import 'vite-plus/test'`. Keeping `declare module 'vitest'` requires a direct `vitest` dependency pinned to Vite+'s exact bundled version. Return `R` for synchronous matchers and `Promise<void>` for asynchronous matchers. Avoid legacy `Assertion<T>` declarations that return the received type, `unknown` or `any`. Keep generic defaults identical or `tsc` reports `TS2428`.
- Register jest-dom matchers with `import '@testing-library/jest-dom/vitest'` in a file listed in `test.setupFiles` or in each test file that uses them. The root entry targets Jest. For type checking, include the TypeScript setup file in `tsconfig.json` or add `@testing-library/jest-dom/vitest` to `compilerOptions.types`. The `types` entry loads declarations only. With jest-dom `<8` or `TS2428`/`TS2320` in `node_modules` `.d.ts` files, set `skipLibCheck: true` and verify matcher types in `.ts` files with `@ts-expect-error` probes. For global test types without a direct `vitest` dependency, use `"vite-plus/test/globals"` in `tsconfig.json` `types` instead of `"vitest/globals"`.
- Migrating from Jest? Follow `node_modules/vite-plus/docs/guide/migrate-jest.md`: `vp migrate` does not convert Jest tests or config. Move `jest.config.*` into `test` in `vite.config.ts` (merge `setupFiles` + `setupFilesAfterEnv` into `test.setupFiles`), convert `jest.*` to `vi` from `vite-plus/test`, rewrite `moduleNameMapper` aliases/extension regexes (anchor with `^.*` and absolute paths), remove `'jest'` from `tsconfig` `types`, and uninstall `jest`, `ts-jest`/`babel-jest`, `@types/jest`, and `jest-environment-*`.

## Running Scripts

Run TypeScript and JavaScript files with `vpx <file>`, for example `vpx ./scripts/seed.ts --dry-run`. It handles enums, decorators, JSX, and tsconfig `paths`, so do not add `tsx` or `ts-node` to run scripts. `vpx --watch <file>` reruns the file when a file it uses changes, in place of `tsx watch`. `vp node <file>` runs plain Node.js.

## Tool Versions

Run `vp toolchain` to show versions and relationships in the active Vite+
release. Add a tool name to select part of the graph. For example, run
`vp toolchain vite`. Use `--global` to ignore the local `vite-plus` package. Use
`vp why <package>` to show the package-manager dependency graph.

## Review Checklist

- [ ] Run `vp install` after pulling remote changes and before getting started.
- [ ] Run `vp check` and `vp test` to format, lint, type check and test changes.
- [ ] Check if there are `vite.config.ts` tasks or `package.json` scripts necessary for validation, run via `vp run <script>`.
- [ ] If setup, runtime, or package-manager behavior looks wrong, run `vp env doctor` and include its output when asking for help.

<!--VITE PLUS END-->

# Maintaining estack

estack ships the skills in `skills/` and `experimental/`, and points at curated third-party skills without copying them. `upstream/` tracks the third-party skills as a skills CLI project: `skills-lock.json` pins each one to a commit, and the gitignored `.agents/skills/` holds the pristine copies that `vp run gen` reads descriptions from. Never copy a third-party skill into either folder.

After you clone, run `vp install`, then `vp config` once to install the git hooks. package.json has no `prepare` script on purpose: pnpm refuses to install a git-hosted dependency that has one, and people install estack from git.

Run `skills` commands in `upstream/` as `vp exec skills`. This uses the CLI version that `package.json` pins and treats `upstream/` as the project.

| To                                          | Run                                                                                          |
| ------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Restore the upstream copies after a clone   | `vp exec skills install` in `upstream/`                                                      |
| Add a third-party skill                     | `vp exec skills add <owner/repo> -s <skill> -a universal -y` in `upstream/`, then `vp run gen` |
| Remove a third-party skill                  | `vp exec skills remove <skill> -y` in `upstream/`, then `vp run gen`                         |
| Move third-party skills to their latest commit | `vp run update-upstream`; add skill names or `--source <owner/repo>` to update fewer  |
| Add or change an own skill                  | Edit `skills/<name>/SKILL.md`, or `experimental/<name>/SKILL.md` for a trial skill, then `vp run check-skills` and `vp run gen`    |
| Make an experimental skill stable           | `git mv experimental/<name> skills/<name>`, remove `metadata.internal`, then `vp run check-skills` and `vp run gen` |
| Add a third-party plugin                    | Add its marketplace and the plugin to `upstream/marketplaces.json`, run `vp run gen`, then add the marketplace's `claude plugin marketplace add` line to the README install steps |

`vp run gen` owns `.claude-plugin/marketplace.json`, `plugins/estack-pack/.claude-plugin/plugin.json`, the `skills` and `license` fields in `package.json`, the skill table between the README markers, and the `LICENSE` copies in `skills/` and `experimental/`. That includes the marketplace's `allowCrossMarketplaceDependenciesOn` list, which gen derives from `upstream/marketplaces.json`. Do not edit them by hand.

The `estack` plugin's root is `skills/`, and the `estack-experimental` plugin's root is `experimental/`, so an install copies only that folder. Hooks, commands, and agents can't ship in either one. Give them their own plugin under `plugins/`, and list it in `render` in `scripts/lib/catalog.ts`. Trial skills are opt-in: `estack-pack`, `skills add --skill '*'`, and `skills sync` all leave them out. Every experimental skill needs `internal: "true"` in its `metadata`. Without it, `skills add --skill '*'` installs the skill, because the skills CLI finds it through `marketplace.json`.

`vp run check-skills` fails on a description over 1,024 characters, the Agent Skills limit, on a wrong `metadata.internal`, on a relative Markdown link that doesn't point at a file in the same skill, and on a test file outside `evals/` and `assets/`. It only warns about a `SKILL.md` over 500 lines or a Markdown file over 40,000 characters.

Every own skill's frontmatter needs `metadata.author`. A skill that adapts someone else's text also needs three things. `metadata.source` names the source as `Adapted from <url>`. `license` gives the source's SPDX license id. A skill written for estack says `license: MIT`, and `vp run gen` combines these fields into each plugin's license. A `NOTICE.md` in the skill's folder gives the source, the creator or copyright line, the license with a link, and what changed; for an MIT source it also holds the full MIT notice. For an Apache-2.0 source, copy its license to `LICENSE.txt` in the skill's folder, say in each changed file that you changed it, and copy the source's `NOTICE` text into `NOTICE.md` if it has one. The notice lives in the skill's folder because `skills add` and `skills sync` copy only that folder. Check the source's license before you adapt it, and leave out text that has none.

Each third-party skill becomes its own plugin, named after the skill, that checks out only the skill's folder at the locked commit. A plugin for the whole source repo would also load the repo's other skills, and fails to load when the repo ships its own plugin manifest. A skill whose `SKILL.md` sits at its repo root is the exception: its plugin fetches the whole repo with a `url` source, because `git-subdir` with path `.` drops the skill's subfolders. Because plugins take skill names, gen refuses an own skill or a plugin name that matches a third-party skill. `skills sync` also installs neither of two skills with one name.

A third-party plugin, listed in `upstream/marketplaces.json`, is a cross-marketplace dependency of the pack rather than a wrapper. It keeps its own id, such as `pstack@pstack-claude`, and its author's updates. Its own dependencies still resolve in its marketplace, and someone who already installed it from that marketplace doesn't get a second copy. Claude Code installs it only from a marketplace the user added, so the README adds each marketplace before the pack. gen refuses a third-party plugin named like any other plugin, because Claude Code prefixes each skill with its plugin name alone.

`vp check` skips `upstream/`, `skills/`, and `experimental/` on purpose. Formatting them rewrites shipped content and breaks the upstream lock hashes. `vp test` skips them too, because skill folders can ship test files that belong to other projects. `vp run test:skills` runs the Python tests of the skills' scripts and skips `evals/`. Put a new one in `tests/<skill>/`, because `skills add` copies everything in a skill's folder to the user. It needs `uv`, which installs the packages that `uv.lock` pins. When a tested script needs a package, add it to the `dev` group in `pyproject.toml` and run `uv lock`. The formatter also skips `.claude-plugin/*.json`, because gen writes those manifests in `JSON.stringify` layout and `vp run gen --check` compares bytes.

`vp run lint:skills` checks the skills' Python scripts, their tests, and the graders in `evals/` with Ruff and ty. Almost every rule is on, as in the author's other Python projects, and `pyproject.toml` says why each exception exists. Fix a layout finding with `uv run --locked ruff format`. A new script without a `.py` extension has to be named in `pyproject.toml`, or nothing checks it. Any new script that runs with plain `python3` also has to be listed under `[tool.mypy]` there, which finds uses of the standard library that Python 3.9 doesn't have.

A skill's eval cases, fixtures, grader, and notes live in its `evals/` folder. SkillEvaluator's strict check rejects names it doesn't know there, so put notes in `EVAL.md`. `skills add` and the plugins install `evals/` with the skill, and only the `files` list in `package.json` leaves it out, so keep private text out of it. When an agent takes a case by hand, give it a copy of the skill without `evals/`, because that folder has the answers.

A `grader.py` has its own tests in `tests/<skill>/grader/`. `controls.toml` lists prepared answers and the scores they should get, and the script that makes each answer is in the folder named after its case. `nothing` has no script. Run them after you change a grader, a case, or its files, and before you pay for a run. You need Docker, but no model or API key. From a Magi checkout next to estack:

```sh
skill=experimental/address-review
uv run --locked --no-env-file --group live python -m magi.cli.live check-grader \
  "../estack/$skill" --controls "../estack/tests/$(basename "$skill")/grader/controls.toml"
```

Magi's `docs/guides/testing-graders.md` explains the results.

Before you commit, run `vp check`, `vp test`, `vp run check-skills`, and `vp run gen --check`. If you changed a skill's Python script, also run `vp run lint:skills` and `vp run test:skills`.

After you change the layout, package.json, or what gen writes, also run `vp run test:install`. It installs a snapshot of the working tree through all three install routes and takes a few minutes. `install-test.yml` runs the same test on pull requests and pushes that change what people install.

`live-install-test.yml` runs `vp run test:install --live` every day. It installs what GitHub serves with the latest skills CLI and Claude Code, so it finds breakage that no commit here caused. When it fails and `install-test.yml` passes, look for a new release of one of those clients first.

Renovate updates the development tools. `.github/renovate.json5` says which ones, and which updates merge themselves once CI passes; the rest wait for you. After a Vite+ update, run `vp config` to refresh the Vite+ section at the top of this file, because neither Renovate nor `vp migrate` does. If the update's PR fails because the `vite` alias doesn't match, run `vp migrate` on its branch first.
