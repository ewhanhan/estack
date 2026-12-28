import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { describe, expect, it, onTestFinished } from "vite-plus/test";
import { checkContent } from "./content.ts";

const check = async (files: Record<string, string>) => {
  const root = await mkdtemp(path.join(tmpdir(), "estack-content-"));
  onTestFinished(async () => {
    await rm(root, { recursive: true, force: true });
  });
  await Promise.all(
    Object.entries({ "skills/vet/SKILL.md": "# vet\n", ...files }).map(async ([file, content]) => {
      await mkdir(path.dirname(path.join(root, file)), { recursive: true });
      await writeFile(path.join(root, file), content);
    }),
  );

  return await checkContent("skills", root);
};

describe(checkContent, () => {
  it.each([
    ["a file from the skill root", "[a](references/a.md)"],
    ["a fragment of a file", "[a](references/a.md#part)"],
    ["a folder", "[a](references/)"],
    ["a target in angle brackets", "[a](<references/a.md>)"],
    ["an image", "![a](references/a.md)"],
    ["a heading on the same page", "[a](#part)"],
    ["a URL", "[a](https://example.com/missing.md)"],
    ["a URL with parentheses in angle brackets", "[a](<https://example.com/a_(b)>)"],
    ["an email address", "[a](mailto:a@example.com)"],
    ["an empty target", "[a](<>)"],
  ])("accepts a link to %s", async (_case, link) => {
    const report = await check({ "skills/vet/SKILL.md": link, "skills/vet/references/a.md": "a" });

    expect(report).toStrictEqual({ errors: [], warnings: [] });
  });

  it("resolves a link from the file that holds it, not from the skill root", async () => {
    const report = await check({
      "skills/vet/references/a.md": "[b](b.md) [c](references/b.md)",
      "skills/vet/references/b.md": "[skill](../SKILL.md)",
    });

    expect(report.errors).toStrictEqual([
      "skills/vet/references/a.md: references/b.md does not exist",
    ]);
  });

  it("refuses a link out of the skill's folder, even to a file that exists", async () => {
    const report = await check({
      "skills/vet/SKILL.md": "[lint](../lint/SKILL.md)",
      "skills/lint/SKILL.md": "# lint\n",
    });

    expect(report.errors).toStrictEqual([
      "skills/vet/SKILL.md: ../lint/SKILL.md is outside the skill's folder, which is all an install copies",
    ]);
  });

  it("ignores links in code, and checks the prose after a fence that holds a shorter fence", async () => {
    const report = await check({
      "skills/vet/SKILL.md": [
        "`[a](inline.md)`",
        "````md",
        "```md",
        "[a](nested.md)",
        "```",
        "````",
        "[a](after.md)",
      ].join("\n"),
    });

    expect(report.errors).toStrictEqual(["skills/vet/SKILL.md: after.md does not exist"]);
  });

  it.each([
    "scripts/test_score.py",
    "scripts/score_test.py",
    "tests/conftest.py",
    "scripts/score.test.ts",
    "scripts/score.spec.mjs",
    "test_score.py",
  ])("refuses the test file %s, because installs copy it", async (file) => {
    const report = await check({ [`skills/vet/${file}`]: "" });

    expect(report.errors).toStrictEqual([
      `skills/vet/${file}: tests ship with the skill; move it to tests/vet/`,
    ]);
  });

  it.each([
    ["a script whose name only resembles a test", "scripts/latest_scores.py"],
    ["a page about tests", "references/test_plan.md"],
    ["an example test for users", "assets/test_example.py"],
  ])("accepts %s", async (_case, file) => {
    const report = await check({ [`skills/vet/${file}`]: "" });

    expect(report).toStrictEqual({ errors: [], warnings: [] });
  });

  it("leaves eval cases alone", async () => {
    const report = await check({
      "skills/vet/evals/files/a.md": `[a](gone.md)${"x".repeat(40_001)}`,
      "skills/vet/evals/files/tests/test_a.py": "",
    });

    expect(report).toStrictEqual({ errors: [], warnings: [] });
  });

  it("warns about a SKILL.md over 500 lines and a Markdown file over 40,000 characters", async () => {
    const report = await check({
      "skills/vet/SKILL.md": "line\n".repeat(501),
      "skills/vet/references/a.md": "x".repeat(40_001),
      "skills/lint/SKILL.md": "line\n".repeat(500),
      "skills/lint/references/a.md": "x".repeat(40_000),
      "skills/lint/references/long.md": "line\n".repeat(501),
    });

    expect(report).toStrictEqual({
      errors: [],
      warnings: [
        "skills/vet/SKILL.md: 501 lines; keep it under 500",
        "skills/vet/references/a.md: 40001 characters; keep it under 40000",
      ],
    });
  });
});
