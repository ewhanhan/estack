import { readdir, readFile } from "node:fs/promises";
import path from "node:path";
import { REPO_ROOT } from "./load.ts";

const MAX_SKILL_LINES = 500;
const MAX_CHARACTERS = 40_000;
const FENCE = /^[ \t]*(?<fence>`{3,}|~{3,})/u;
const INLINE_CODE = /`[^`\n]+`/gu;
const LINK = /\]\((?:<(?<angle>[^<>\n]*)>|(?<plain>[^\s()]+(?:\([^\s()]*\)[^\s()]*)*))/gu;
const URL_SCHEME = /^[a-z][a-z\d+.-]*:/iu;

const TEST_NAME = /^(?:test_.*|.*_test|conftest)\.py$|\.(?:test|spec)\.[cm]?[jt]sx?$/u;
const MAY_HOLD_TESTS = /^(?:evals|assets)\//u;

const withoutCode = (markdown: string) => {
  let open = "";

  const prose = markdown.split("\n").filter((line) => {
    const fence = FENCE.exec(line)?.groups?.["fence"] ?? "";

    if (open === "") {
      open = fence;

      return fence === "";
    }

    if (fence.startsWith(open) && line.trim() === fence) {
      open = "";
    }

    return false;
  });

  return prose.join("\n").replaceAll(INLINE_CODE, "");
};

const relativeLinks = (markdown: string) =>
  [...withoutCode(markdown).matchAll(LINK)].flatMap(({ groups }) => {
    const link = groups?.["angle"] ?? groups?.["plain"] ?? "";
    const [file = ""] = link.split(/[?#]/u);

    return file === "" || URL_SCHEME.test(link) ? [] : [file];
  });

const checkSkill = async (root: string, skill: string) => {
  const entries = await readdir(path.join(root, skill), { recursive: true });
  const shipped = new Set(["", ...entries]);

  const files = entries.filter((file) => file.endsWith(".md") && !file.startsWith("evals/"));

  const strayTests = entries
    .filter((file) => TEST_NAME.test(path.basename(file)) && !MAY_HOLD_TESTS.test(file))
    .map(
      (file) =>
        `${path.join(skill, file)}: tests ship with the skill; move it to tests/${path.basename(skill)}/`,
    );

  const reports = await Promise.all(
    files.map(async (file) => {
      const text = await readFile(path.join(root, skill, file), "utf-8");
      const lines = text.trimEnd().split("\n").length;
      const name = path.join(skill, file);

      const errors = relativeLinks(text).flatMap((link) => {
        const target = path.join(path.dirname(file), link).replace(/\/$/u, "");

        if (path.isAbsolute(link) || target.startsWith("..")) {
          return [`${name}: ${link} is outside the skill's folder, which is all an install copies`];
        }

        return shipped.has(target === "." ? "" : target) ? [] : [`${name}: ${link} does not exist`];
      });

      return {
        errors,
        warnings: [
          ...(file === "SKILL.md" && lines > MAX_SKILL_LINES
            ? [`${name}: ${lines} lines; keep it under ${MAX_SKILL_LINES}`]
            : []),
          ...(text.length > MAX_CHARACTERS
            ? [`${name}: ${text.length} characters; keep it under ${MAX_CHARACTERS}`]
            : []),
        ],
      };
    }),
  );

  return {
    errors: [...strayTests, ...reports.flatMap((r) => r.errors)],
    warnings: reports.flatMap((r) => r.warnings),
  };
};

/**
 * Checks the files of every skill in `dir`, except its `evals/`, whose sample inputs may be broken or large on purpose.
 *
 * - A test must stay out of the skill's folder, because installs copy all of it. `assets/` may hold example tests for
 *   users.
 * - A relative link must point at a file in the same skill, because installs copy one skill folder at a time.
 * - A SKILL.md should stay under 500 lines, as https://agentskills.io/specification#progressive-disclosure recommends.
 * - A Markdown file should stay under 40,000 characters. Agents cap what a tool call returns, so a longer file can
 *   reach the model cut short.
 */
export const checkContent = async (dir: string, root = REPO_ROOT) => {
  const entries = await readdir(path.join(root, dir), { withFileTypes: true });
  const skills = entries.filter((entry) => entry.isDirectory());

  const reports = await Promise.all(
    skills.map(async (s) => await checkSkill(root, path.join(dir, s.name))),
  );

  return {
    errors: reports.flatMap((r) => r.errors),
    warnings: reports.flatMap((r) => r.warnings),
  };
};
