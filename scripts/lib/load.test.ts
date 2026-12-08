import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { describe, expect, it, onTestFinished } from "vite-plus/test";
import { loadOwnSkills, loadRepo } from "./load.ts";

const SHA = "c".repeat(40);
const VET = "skills/vet/SKILL.md";

const skill = (name: string, description = `${name} does a thing.`) =>
  `---\nname: ${name}\ndescription: ${description}\nmetadata:\n  author: me\n---\n\n# ${name}\n`;

const packageJson = (url: string) =>
  JSON.stringify({ name: "estack", version: "1.0.0", repository: { type: "git", url } });

const lock = (entry: Record<string, string | null> = {}) =>
  JSON.stringify({
    version: 2,
    skills: {
      "find-skills": {
        source: "acme/tools",
        sourceType: "github",
        skillPath: "skills/find-skills/SKILL.md",
        commit: SHA,
        computedHash: "hash",
        ...entry,
      },
    },
  });

const validRepo = {
  "package.json": packageJson("git+https://github.com/me/estack.git"),
  "README.md": "# estack\n",
  [VET]: skill("vet"),
  "upstream/skills-lock.json": lock(),
  "upstream/.agents/skills/find-skills/SKILL.md": skill(
    "find-skills",
    "Finds skills. More detail.",
  ),
};

const repoWith = async (overrides: Record<string, string | null> = {}) => {
  const root = await mkdtemp(path.join(tmpdir(), "estack-load-"));
  onTestFinished(async () => {
    await rm(root, { recursive: true, force: true });
  });
  const files = Object.entries({ ...validRepo, ...overrides });
  await Promise.all(
    files.map(async ([file, content]) => {
      if (content === null) {
        return;
      }

      await mkdir(path.dirname(path.join(root, file)), { recursive: true });
      await writeFile(path.join(root, file), content);
    }),
  );

  return root;
};

describe(loadRepo, () => {
  it("reads package.json, README.md, the own skills, and the locked upstream skills", async () => {
    const { catalog, packageJson: pkg, readme } = await loadRepo(await repoWith());
    expect(catalog).toStrictEqual({
      name: "estack",
      repo: { owner: "me", repo: "estack" },
      own: [{ name: "vet", description: "vet does a thing." }],
      upstream: [
        {
          name: "find-skills",
          source: "acme/tools",
          commit: SHA,
          dir: "skills/find-skills",
          description: "Finds skills. More detail.",
        },
      ],
    });
    expect(pkg).toMatchObject({ version: "1.0.0", repository: { type: "git" } });
    expect(readme).toBe("# estack\n");
  });

  it("keeps package.json fields in their written order, because gen writes the file back", async () => {
    const { packageJson: pkg } = await loadRepo(await repoWith());
    expect(JSON.stringify(pkg)).toBe(validRepo["package.json"]);
  });

  it.each([
    "git+https://github.com/me/estack.git",
    "https://github.com/me/estack",
    "git@github.com:me/estack.git",
  ])("reads the owner and repo from %s", async (url) => {
    const { catalog } = await loadRepo(await repoWith({ "package.json": packageJson(url) }));
    expect(catalog.repo).toStrictEqual({ owner: "me", repo: "estack" });
  });

  it("refuses a repository that is not on GitHub", async () => {
    const root = await repoWith({ "package.json": packageJson("https://gitlab.com/me/estack") });
    await expect(loadRepo(root)).rejects.toThrow("repository.url is not a GitHub repository");
  });

  it.each([
    [
      "a source that is not on GitHub",
      { sourceType: "local" },
      "only GitHub sources can become wrapper plugins",
    ],
    ["an abbreviated commit", { commit: "c0ffee1" }, "must be a full commit SHA"],
    ["no commit", { commit: null }, "must be a full commit SHA"],
    [
      "a path that is not a SKILL.md",
      { skillPath: "skills/find-skills/README.md" },
      "skillPath must name a SKILL.md",
    ],
  ])("refuses a lock entry with %s", async (_case, entry, message) => {
    const root = await repoWith({ "upstream/skills-lock.json": lock(entry) });
    await expect(loadRepo(root)).rejects.toThrow(`upstream/skills-lock.json: ✖ ${message}`);
  });

  it("reads a skill at its repo root as the folder .", async () => {
    const root = await repoWith({ "upstream/skills-lock.json": lock({ skillPath: "SKILL.md" }) });
    const { catalog } = await loadRepo(root);
    expect(catalog.upstream.map((s) => s.dir)).toStrictEqual(["."]);
  });

  it("refuses a lock that is not JSON", async () => {
    const root = await repoWith({ "upstream/skills-lock.json": "{" });
    await expect(loadRepo(root)).rejects.toThrow("upstream/skills-lock.json: ✖ ");
  });

  it("says how to restore a missing upstream copy", async () => {
    const root = await repoWith({ "upstream/.agents/skills/find-skills/SKILL.md": null });
    await expect(loadRepo(root)).rejects.toThrow(
      "upstream/.agents/skills does not match the lock; run `vp exec skills install` in upstream/:\n" +
        "upstream/.agents/skills/find-skills/SKILL.md: ✖ file is missing",
    );
  });

  it("reports every invalid input in one error", async () => {
    const root = await repoWith({
      "package.json": packageJson("https://gitlab.com/me/estack"),
      "upstream/skills-lock.json": "{",
      "README.md": null,
      [VET]: skill("other"),
    });

    const rejection = loadRepo(root);

    await expect(rejection).rejects.toThrow("repository.url is not a GitHub repository");
    await expect(rejection).rejects.toThrow("upstream/skills-lock.json: ✖");
    await expect(rejection).rejects.toThrow("README.md: ✖ file is missing");
    await expect(rejection).rejects.toThrow(`${VET}: ✖`);
  });
});

describe(loadOwnSkills, () => {
  it("treats each folder as a skill and ignores files beside them", async () => {
    const root = await repoWith({
      "skills/.DS_Store": "",
      "skills/notes.md": "x",
    });

    await expect(loadOwnSkills(root)).resolves.toStrictEqual([
      { name: "vet", description: "vet does a thing." },
    ]);
  });

  it.each([
    ["no SKILL.md", { [VET]: null, "skills/vet/notes.md": "x" }, "file is missing"],
    ["no frontmatter", { [VET]: "# vet\n" }, "no frontmatter block"],
    [
      "frontmatter that is not a mapping",
      { [VET]: "---\n- a\n---\n" },
      "Invalid input: expected object, received array",
    ],
    ["YAML that does not parse", { [VET]: "---\nname: [unclosed\n---\n" }, ""],
    [
      "a name for another folder",
      { [VET]: skill("other") },
      `name must match the skill's folder, "vet"`,
    ],
    ["no description", { [VET]: "---\nname: vet\n---\n" }, "description is missing"],
    ["a blank description", { [VET]: skill("vet", '"  "') }, "description is empty"],
    [
      "no metadata",
      { [VET]: "---\nname: vet\ndescription: d\n---\n" },
      "metadata.author is missing",
    ],
    [
      "a blank author",
      { [VET]: "---\nname: vet\ndescription: d\nmetadata:\n  author: ' '\n---\n" },
      "metadata.author is empty",
    ],
    [
      "a metadata value that is not a string",
      { [VET]: "---\nname: vet\ndescription: d\nmetadata:\n  author: me\n  version: 1\n---\n" },
      "metadata values must be strings",
    ],
    [
      "a license that is not a string",
      { [VET]: "---\nname: vet\ndescription: d\nlicense: [MIT]\nmetadata:\n  author: me\n---\n" },
      "license must be a string",
    ],
    [
      "an adapted source but no license",
      {
        [VET]:
          "---\nname: vet\ndescription: d\nmetadata:\n  author: me\n  source: Adapted from https://example.com\n---\n",
      },
      "a skill adapted from someone else's text needs its license",
    ],
    [
      "an adapted source in lowercase but no license",
      {
        [VET]:
          "---\nname: vet\ndescription: d\nmetadata:\n  author: me\n  source: adapted from https://example.com\n---\n",
      },
      "a skill adapted from someone else's text needs its license",
    ],
    [
      "an adapted source and a blank license",
      {
        [VET]:
          "---\nname: vet\ndescription: d\nlicense: ' '\nmetadata:\n  author: me\n  source: Adapted from https://example.com\n---\n",
      },
      "license must be an SPDX license expression",
    ],
    [
      "an adapted source and a license that is not an SPDX expression",
      {
        [VET]:
          "---\nname: vet\ndescription: d\nlicense: none stated\nmetadata:\n  author: me\n  source: Adapted from https://example.com\n---\n",
      },
      "license must be an SPDX license expression",
    ],
  ])("reports a skill with %s", async (_case, overrides, message) => {
    await expect(loadOwnSkills(await repoWith(overrides))).rejects.toThrow(`${VET}: ✖ ${message}`);
  });

  it("accepts an adapted skill with a license, and a skill based on a source without one", async () => {
    const root = await repoWith({
      [VET]:
        "---\nname: vet\ndescription: d\nlicense: CC-BY-3.0 AND MIT\nmetadata:\n  author: me\n  source: Adapted from https://example.com\n---\n",
      "skills/lint/SKILL.md":
        "---\nname: lint\ndescription: d\nmetadata:\n  author: me\n  source: Based on a book\n---\n",
    });

    await expect(loadOwnSkills(root)).resolves.toHaveLength(2);
  });

  it("reports every invalid skill in one error", async () => {
    const root = await repoWith({
      [VET]: "# vet\n",
      "skills/lint/SKILL.md": skill("other"),
    });

    await expect(loadOwnSkills(root)).rejects.toThrow(
      /^invalid skills in skills\/:\n(?=[\s\S]*vet\/SKILL\.md)(?=[\s\S]*lint\/SKILL\.md)/u,
    );
  });
});
