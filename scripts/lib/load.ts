import { readdir, readFile } from "node:fs/promises";
import path from "node:path";
import parseSpdx from "spdx-expression-parse";
import { parse as parseYaml } from "yaml";
import { z } from "zod";
import { EXPERIMENTAL_DIR, OWN_SKILLS_DIR } from "./catalog.ts";
import type { Catalog, ExternalMarketplace } from "./catalog.ts";

/** The repository root. Every path the scripts read or write is relative to it. */
export const REPO_ROOT = path.resolve(import.meta.dirname, "../..");

/** The skills CLI at the version package.json pins. */
export const SKILLS_BIN = path.join(REPO_ROOT, "node_modules", ".bin", "skills");

const FRONTMATTER = /^---\r?\n(?<yaml>[\s\S]*?)\r?\n---(?:\r?\n|$)/u;
const GITHUB_URL = /github\.com[/:](?<owner>[\w.-]+)\/(?<repo>[\w.-]+?)(?:\.git)?$/u;
const FULL_SHA = /^[0-9a-f]{40}$/u;
const SKILL_FILE = /(?:^|\/)SKILL\.md$/u;
const GITHUB_REPO = /^[\w.-]+\/[\w.-]+$/u;
const PLUGIN_NAME = /^[A-Za-z0-9][A-Za-z0-9._-]*$/u;
const NAME_RULE = "use only letters, digits, ., _, and -, and start with a letter or digit";
const MAX_DESCRIPTION = 1024;
const UNPINNED = "must be a full commit SHA; run `vp run update-upstream`";

const fileText = z.string({
  error: (issue) => (issue.input === null ? "file is missing" : undefined),
});

const textFormat = <T>(decode: (text: string) => T) =>
  fileText.transform((text, context) => {
    try {
      return decode(text);
    } catch (error) {
      context.addIssue({
        code: "custom",
        message: error instanceof Error ? error.message : String(error),
      });

      return z.NEVER;
    }
  });

const json = textFormat((text) => {
  const value: unknown = JSON.parse(text);

  return value;
});

const frontmatter = textFormat((text) => {
  const yaml = FRONTMATTER.exec(text)?.groups?.["yaml"];

  if (yaml === undefined) {
    throw new Error("no frontmatter block");
  }

  const value: unknown = parseYaml(yaml);

  return value;
});

const isSpdxExpression = (text: string) => {
  try {
    parseSpdx(text);

    return true;
  } catch {
    return false;
  }
};

const PackageFields = z.object({
  name: z.string(),
  license: z.string(),
  repository: z.object({
    url: z.string().regex(GITHUB_URL, "repository.url is not a GitHub repository"),
  }),
});

// WARNING: z.object moves its declared keys first, so the record side carries package.json's field order to gen's write.
const PackageJson = json.pipe(z.intersection(z.record(z.string(), z.json()), PackageFields));

const LockFile = json.pipe(
  z.object({
    skills: z.record(
      z.string(),
      z.object({
        source: z.string(),
        sourceType: z.literal("github", {
          error: "only GitHub sources can become wrapper plugins",
        }),
        skillPath: z.string().regex(SKILL_FILE, "skillPath must name a SKILL.md"),
        commit: z.string({ error: UNPINNED }).regex(FULL_SHA, UNPINNED),
      }),
    ),
  }),
);

const MarketplaceName = z
  .string()
  .regex(PLUGIN_NAME, `marketplace names ${NAME_RULE}`)
  .refine((name) => !name.includes(".."), "marketplace names must not contain ..");

const MarketplacesFile = json.pipe(
  z
    .record(
      MarketplaceName,
      z.object({
        source: z.string().regex(GITHUB_REPO, "source must be a GitHub owner/repo"),
        plugins: z
          .array(z.string().regex(PLUGIN_NAME, `plugin names ${NAME_RULE}`))
          .min(1, "plugins must name at least one plugin"),
      }),
      {
        // WARNING: zod reports a bad key only as "Invalid key in record" and keeps the key schema's messages in issue.issues.
        error: (issue) =>
          issue.code === "invalid_key" ? issue.issues.map((i) => i.message).join("; ") : undefined,
      },
    )
    .transform((file) =>
      Object.entries(file).map(
        ([name, { source, plugins }]) => ({ name, source, plugins }) satisfies ExternalMarketplace,
      ),
    ),
);

const UpstreamSkillFile = frontmatter.pipe(z.object({ description: z.string() }));

const ownSkillFile = (dir: string, folder: string) =>
  frontmatter
    .pipe(
      z.object({
        name: z.literal(folder, { error: `name must match the skill's folder, "${folder}"` }),
        description: z
          .string({ error: "description is missing" })
          .trim()
          .min(1, "description is empty")
          .max(
            MAX_DESCRIPTION,
            `description is over the Agent Skills limit of ${MAX_DESCRIPTION} characters`,
          ),
        license: z
          .string({ error: "license must be a string" })
          .refine(
            isSpdxExpression,
            "license must be an SPDX license expression, such as MIT or CC-BY-4.0",
          )
          .optional(),
        metadata: z
          .object(
            {
              author: z
                .string({ error: "metadata.author is missing" })
                .trim()
                .min(1, "metadata.author is empty"),
            },
            { error: "metadata.author is missing" },
          )
          .catchall(z.string({ error: "metadata values must be strings" })),
      }),
    )
    .refine(
      ({ metadata, license }) =>
        metadata["source"]?.toLowerCase().startsWith("adapted from ") !== true ||
        license !== undefined,
      { path: ["license"], error: "a skill adapted from someone else's text needs its license" },
    )
    .refine(({ metadata }) => (metadata["internal"] === "true") === (dir === EXPERIMENTAL_DIR), {
      path: ["metadata", "internal"],
      error:
        dir === EXPERIMENTAL_DIR
          ? `an experimental skill needs metadata.internal: "true", so that \`skills add --skill '*'\` skips it`
          : "only an experimental skill can set metadata.internal, because `skills add --skill '*'` skips it",
    })
    .transform(({ name, description }) => ({ name, description }));

/** Reads a UTF-8 file, or returns null when nothing exists at `file`. */
export const readIfExists = async (file: string) => {
  try {
    return await readFile(file, "utf-8");
  } catch (error) {
    if (error instanceof Error && "code" in error && error.code === "ENOENT") {
      return null;
    }

    throw error;
  }
};

const readParsed = async <T>(schema: z.ZodType<T>, root: string, file: string) => {
  const result = schema.safeParse(await readIfExists(path.join(root, file)));

  if (!result.success) {
    throw new Error(`${file}: ${z.prettifyError(result.error)}`);
  }

  return result.data;
};

const settleAll = async <T>(heading: string, promises: Promise<T>[]) => {
  const results = await Promise.allSettled(promises);

  const failures = results.flatMap((r) =>
    r.status === "rejected"
      ? [r.reason instanceof Error ? r.reason.message : String(r.reason)]
      : [],
  );

  if (failures.length > 0) {
    throw new Error([heading, ...failures].join("\n"));
  }

  return results.flatMap((r) => (r.status === "fulfilled" ? [r.value] : []));
};

const parseRepoSlug = (url: string) => {
  const { owner, repo } = GITHUB_URL.exec(url)?.groups ?? {};

  if (owner === undefined || repo === undefined) {
    throw new Error(`package.json: repository.url is not a GitHub repository: ${url}`);
  }

  return { owner, repo };
};

/**
 * Reads and validates the own skills in `dir`: each folder in it is one skill, and files beside them are ignored, as
 * agents ignore them.
 *
 * @throws {Error} One error that lists every invalid skill, so a single run reports them all.
 */
export const loadOwnSkills = async (dir: string, root = REPO_ROOT) => {
  const entries = await readdir(path.join(root, dir), { withFileTypes: true });
  const folders = entries.filter((entry) => entry.isDirectory()).map((entry) => entry.name);

  return await settleAll(
    `invalid skills in ${dir}/:`,
    folders.map(
      async (folder) =>
        await readParsed(ownSkillFile(dir, folder), root, path.join(dir, folder, "SKILL.md")),
    ),
  );
};

const readUpstream = async (root: string) => {
  const lock = await readParsed(LockFile, root, "upstream/skills-lock.json");

  return await settleAll(
    "upstream/.agents/skills does not match the lock; run `vp exec skills install` in upstream/:",
    Object.entries(lock.skills).map(async ([name, { source, commit, skillPath }]) => {
      const file = path.join("upstream", ".agents", "skills", name, "SKILL.md");
      const { description } = await readParsed(UpstreamSkillFile, root, file);

      return { name, source, commit, description, dir: path.posix.dirname(skillPath) };
    }),
  );
};

/**
 * Reads and validates every input that `render` needs: package.json, README.md, LICENSE, the own skills,
 * upstream/skills-lock.json with the pristine copies that `skills install` restores under upstream/.agents/skills, and
 * upstream/marketplaces.json, which names the third-party plugin marketplaces and the plugins the pack depends on.
 *
 * @throws {Error} An error that names each invalid file and every problem in it.
 */
export const loadRepo = async (root = REPO_ROOT) => {
  const inputs = [
    readParsed(PackageJson, root, "package.json"),
    loadOwnSkills(OWN_SKILLS_DIR, root),
    loadOwnSkills(EXPERIMENTAL_DIR, root),
    readUpstream(root),
    readParsed(MarketplacesFile, root, "upstream/marketplaces.json"),
    readParsed(fileText, root, "README.md"),
    readParsed(fileText, root, "LICENSE"),
  ] as const;

  const settled = await Promise.allSettled(inputs);

  const failures = settled.flatMap((r) =>
    r.status === "rejected"
      ? [r.reason instanceof Error ? r.reason.message : String(r.reason)]
      : [],
  );

  if (failures.length > 0) {
    throw new Error(failures.join("\n"));
  }

  const [packageJson, own, experimental, upstream, marketplaces, readme, license] =
    await Promise.all(inputs);

  const catalog: Catalog = {
    name: packageJson.name,
    repo: parseRepoSlug(packageJson.repository.url),
    license: packageJson.license,
    own,
    experimental,
    upstream,
    marketplaces,
  };

  return { catalog, packageJson, readme, license };
};
