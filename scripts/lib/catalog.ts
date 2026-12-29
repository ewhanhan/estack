import parseSpdx from "spdx-expression-parse";

/** A GitHub repository. */
export interface RepoSlug {
  owner: string;
  repo: string;
}

/** A skill authored in this repo, in `skills/<name>/` or `experimental/<name>/`. */
export interface OwnSkill {
  name: string;
  description: string;
  /** The SPDX expression for the skill's text. */
  license: string;
}

/** A third-party skill that upstream/skills-lock.json pins; the marketplace points at its source and never copies it. */
export interface UpstreamSkill {
  name: string;
  /** GitHub `owner/repo`. */
  source: string;
  /** The skill's folder relative to the source repo root, such as `skills/find-skills`, or `.` when the skill is the repo root. */
  dir: string;
  /** The full commit SHA the lock pins. */
  commit: string;
  description: string;
}

/** A plugin marketplace other than this repo's. The pack depends on its plugins, and Claude Code installs them from it. */
export interface ExternalMarketplace {
  /** The marketplace's `name`, which follows `@` in a plugin id. */
  name: string;
  /** GitHub `owner/repo` that hosts the marketplace, as `claude plugin marketplace add` takes it. */
  source: string;
  /** The plugins the pack depends on. */
  plugins: string[];
}

/** A JSON value: what every generated .json file holds. */
export type Json = string | number | boolean | null | Json[] | { [key: string]: Json };

/** Everything the generated files describe. `name` is the package name, which also names the content plugin. */
export interface Catalog {
  name: string;
  repo: RepoSlug;
  /** The stable skills, in {@link OWN_SKILLS_DIR}. */
  own: OwnSkill[];
  /** The trial skills, in {@link EXPERIMENTAL_DIR}. */
  experimental: OwnSkill[];
  upstream: UpstreamSkill[];
  marketplaces: ExternalMarketplace[];
}

/** A file that {@link render} produces: a repo-relative path and the file's complete contents. */
export interface GeneratedFile {
  path: string;
  content: string;
}

const README_START = "<!-- skills:start -->";
const README_END = "<!-- skills:end -->";
const FIRST_SENTENCE = /^.+?[.!?](?=\s|$)/u;
const collator = new Intl.Collator("en");

/**
 * Where own skills live, relative to the repo root. `skills sync` finds a dependency's skills in this folder, so a
 * project gets the own skills of the estack version it installed.
 */
export const OWN_SKILLS_DIR = "skills";

/**
 * Where trial skills live, outside `skills/` because installs of the content plugin and the package copy all of that
 * folder. WARNING: the skills CLI finds these skills through marketplace.json, so each one must set
 * `metadata.internal`, or `skills add --skill '*'` installs it with the stable ones.
 */
export const EXPERIMENTAL_DIR = "experimental";

/** The license in the repo's LICENSE file, which covers every own skill that states no other. */
export const REPO_LICENSE = "MIT";

const json = (value: Json) => `${JSON.stringify(value, null, 2)}\n`;

const byName = (a: { name: string }, b: { name: string }) => collator.compare(a.name, b.name);

const firstDuplicate = (names: string[]) =>
  names.find((name, index) => names.indexOf(name) !== index);

const firstSentence = (description: string) => {
  const flat = description.replaceAll(/\s+/gu, " ").trim();

  return FIRST_SENTENCE.exec(flat)?.[0] ?? flat;
};

const spdxText = (node: parseSpdx.Info): string =>
  "conjunction" in node
    ? `(${spdxText(node.left)} ${node.conjunction.toUpperCase()} ${spdxText(node.right)})`
    : [
        `${node.license}${node.plus === true ? "+" : ""}`,
        ...(node.exception === undefined ? [] : [node.exception]),
      ].join(" WITH ");

const andTerms = (node: parseSpdx.Info): string[] =>
  "conjunction" in node && node.conjunction === "and"
    ? [...andTerms(node.left), ...andTerms(node.right)]
    : [spdxText(node)];

const folderLicense = (skills: OwnSkill[]) => {
  const terms = new Set(skills.flatMap((s) => andTerms(parseSpdx(s.license))));
  terms.delete(REPO_LICENSE);

  return [REPO_LICENSE, ...[...terms].toSorted((a, b) => collator.compare(a, b))].join(" AND ");
};

const tableCell = (text: string) => text.replaceAll("|", String.raw`\|`);

const isRepoRoot = (s: UpstreamSkill) => s.dir === ".";

const skillLink = (s: UpstreamSkill) => {
  const tree = `https://github.com/${s.source}/tree/${s.commit}`;

  return isRepoRoot(s) ? tree : `${tree}/${s.dir}`;
};

// WARNING: git-subdir with path "." checks out only the root's files and drops subfolders such as references/, and path "" fails validation.
const pluginSource = (s: UpstreamSkill) => {
  const repoUrl = `https://github.com/${s.source}.git`;

  return isRepoRoot(s)
    ? { source: "url", url: repoUrl, sha: s.commit }
    : { source: "git-subdir", url: repoUrl, path: s.dir, sha: s.commit };
};

const folderPlugin = ({
  name,
  description,
  license,
  dir,
}: {
  name: string;
  description: string;
  license: string;
  dir: string;
}) => ({ name, description, license, source: `./${dir}`, strict: false, skills: ["./"] });

const ownRows = (dir: string, skills: OwnSkill[]) =>
  skills
    .toSorted(byName)
    .map((s) => `| [${s.name}](./${dir}/${s.name}) | ${tableCell(firstSentence(s.description))} |`);

const readmeTable = ({ name, own, experimental, upstream }: Catalog) => {
  const upstreamRows = upstream.toSorted(byName).map((s) => {
    const repo = `https://github.com/${s.source}`;

    return `| [${s.name}](${skillLink(s)}) | ${tableCell(firstSentence(s.description))} | [${s.source}](${repo}) |`;
  });

  return [
    `### ${name}`,
    "",
    "| Skill | Description |",
    "| --- | --- |",
    ...ownRows(OWN_SKILLS_DIR, own),
    "",
    "### Experimental",
    "",
    "| Skill | Description |",
    "| --- | --- |",
    ...ownRows(EXPERIMENTAL_DIR, experimental),
    "",
    "### Curated",
    "",
    "| Skill | Description | Source |",
    "| --- | --- | --- |",
    ...upstreamRows,
  ].join("\n");
};

const replaceBlock = (readme: string, block: string) => {
  const start = readme.indexOf(README_START);
  const end = readme.indexOf(README_END);

  if (start === -1 || end < start) {
    throw new Error(`README.md needs ${README_START} and ${README_END} markers, in that order`);
  }

  return `${readme.slice(0, start + README_START.length)}\n\n${block}\n\n${readme.slice(end)}`;
};

/**
 * Renders every file derived from the catalog:
 *
 * - `.claude-plugin/marketplace.json` lists the content plugin, the experimental plugin, the pack plugin, and one
 *   wrapper plugin per upstream skill, named after the skill. The content and experimental plugins are rooted at their
 *   skill folders, so an install copies those skills and not the rest of this repo. The experimental plugin stays
 *   listed when it has no skills, because Claude Code stops loading an installed plugin that its marketplace no longer
 *   lists. The `license` of each of these two combines {@link REPO_LICENSE}, because the folder ships LICENSE, with the
 *   licenses of the skills in it. A wrapper checks out only the skill's folder at the locked commit, so it cannot pick
 *   up sibling skills or clash with a plugin manifest the source repo ships. When the catalog names external
 *   marketplaces, `allowCrossMarketplaceDependenciesOn` lists them; Claude Code installs a dependency from another
 *   marketplace only when the root marketplace allows it.
 * - The pack plugin's `plugin.json` depends on the content plugin, every wrapper, and each external plugin as
 *   `plugin@marketplace`, so one install brings them all in at the scope the user picked. An external plugin keeps its
 *   own id and comes from its own marketplace. The pack leaves the experimental plugin out, so trial skills are opt-in.
 * - `package.json` gets a `skills` field that pins each upstream skill to its locked commit. `skills sync` reads it in
 *   a project that depends on this package, and links the own skills from the package itself. External plugins stay
 *   out of it, and out of the README table, because those list skills only. Its `license` is the content plugin's,
 *   because the package ships only those skills.
 * - `README.md` gets the skill table between its `<!-- skills:start -->` and `<!-- skills:end -->` markers.
 * - Each own skill folder gets a copy of `LICENSE`, because its plugin ships nothing from outside the folder.
 *
 * @param current - The hand-written package.json and README.md that the generated parts go into, and the LICENSE text.
 * @throws {Error} When two plugins or two skills share a name, or the README lacks its markers. Plugin names clash
 *   across marketplaces too, because Claude Code prefixes each skill with its plugin name alone.
 */
export const render = (
  catalog: Catalog,
  current: { packageJson: { [field: string]: Json }; readme: string; license: string },
) => {
  const { name, repo } = catalog;
  const license = folderLicense(catalog.own);
  const experimental = `${name}-experimental`;
  const pack = `${name}-pack`;
  const upstream = catalog.upstream.toSorted(byName);

  const wrappers = upstream.map((s) => ({
    name: s.name,
    description: `${firstSentence(s.description)} From ${s.source}.`,
    source: pluginSource(s),
    strict: false,
    skills: ["./"],
  }));

  const externalPlugins = catalog.marketplaces.flatMap((m) =>
    m.plugins.map((plugin) => ({ plugin, id: `${plugin}@${m.name}` })),
  );

  const pluginClash = firstDuplicate([
    name,
    experimental,
    pack,
    ...upstream.map((s) => s.name),
    ...externalPlugins.map((p) => p.plugin),
  ]);

  if (pluginClash !== undefined) {
    throw new Error(`plugin name ${pluginClash} is used twice`);
  }

  const skillClash = firstDuplicate(
    [...catalog.own, ...catalog.experimental, ...upstream].map((s) => s.name),
  );

  if (skillClash !== undefined) {
    throw new Error(
      `skill name ${skillClash} is used twice across ${OWN_SKILLS_DIR}/, ${EXPERIMENTAL_DIR}/, and the upstream picks`,
    );
  }

  const packDir = `plugins/${pack}`;
  const packDescription = `${name} plus every curated third-party skill and plugin`;

  const allowCrossMarketplaceDependenciesOn = catalog.marketplaces
    .map((m) => m.name)
    .toSorted((a, b) => collator.compare(a, b));

  const owner = { name: repo.owner };
  const slug = `${repo.owner}/${repo.repo}`;

  const plugins = [
    folderPlugin({
      name,
      license,
      description: `Skills authored in ${slug}`,
      dir: OWN_SKILLS_DIR,
    }),
    folderPlugin({
      license: folderLicense(catalog.experimental),
      name: experimental,
      description: `Trial skills from ${slug} that may change or go away`,
      dir: EXPERIMENTAL_DIR,
    }),
    { name: pack, description: packDescription, source: `./${packDir}` },
    ...wrappers,
  ];

  const marketplace =
    allowCrossMarketplaceDependenciesOn.length > 0
      ? { name, owner, allowCrossMarketplaceDependenciesOn, plugins }
      : { name, owner, plugins };

  const packPlugin = {
    name: pack,
    description: packDescription,
    dependencies: [
      name,
      ...upstream.map((s) => s.name),
      ...externalPlugins.map((p) => p.id).toSorted((a, b) => collator.compare(a, b)),
    ],
  };

  const pinnedSources = Map.groupBy(
    upstream.toSorted((a, b) => collator.compare(a.source, b.source)),
    (s) => `${s.source}#${s.commit}`,
  );

  const skillsField = [...pinnedSources].map(([source, skills]) => ({
    source,
    skills: skills.map((s) => s.name),
  }));

  return [
    { path: ".claude-plugin/marketplace.json", content: json(marketplace) },
    { path: `${packDir}/.claude-plugin/plugin.json`, content: json(packPlugin) },
    {
      path: "package.json",
      content: json({ ...current.packageJson, license, skills: skillsField }),
    },
    { path: "README.md", content: replaceBlock(current.readme, readmeTable(catalog)) },
    { path: `${OWN_SKILLS_DIR}/LICENSE`, content: current.license },
    { path: `${EXPERIMENTAL_DIR}/LICENSE`, content: current.license },
  ] satisfies GeneratedFile[];
};
