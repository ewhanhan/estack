/** A GitHub repository. */
export interface RepoSlug {
  owner: string;
  repo: string;
}

/** A skill authored in this repo, in `skills/<name>/`. */
export interface OwnSkill {
  name: string;
  description: string;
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

/** A JSON value: what every generated .json file holds. */
export type Json = string | number | boolean | null | Json[] | { [key: string]: Json };

/** Everything the generated files describe. `name` is the package name, which also names the content plugin. */
export interface Catalog {
  name: string;
  repo: RepoSlug;
  own: OwnSkill[];
  upstream: UpstreamSkill[];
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

const json = (value: Json) => `${JSON.stringify(value, null, 2)}\n`;

const byName = (a: { name: string }, b: { name: string }) => collator.compare(a.name, b.name);

const firstDuplicate = (names: string[]) =>
  names.find((name, index) => names.indexOf(name) !== index);

const firstSentence = (description: string) => {
  const flat = description.replaceAll(/\s+/gu, " ").trim();

  return FIRST_SENTENCE.exec(flat)?.[0] ?? flat;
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

const readmeTable = ({ name, own, upstream }: Catalog) => {
  const ownRows = own
    .toSorted(byName)
    .map(
      (s) =>
        `| [${s.name}](./${OWN_SKILLS_DIR}/${s.name}) | ${tableCell(firstSentence(s.description))} |`,
    );

  const upstreamRows = upstream.toSorted(byName).map((s) => {
    const repo = `https://github.com/${s.source}`;

    return `| [${s.name}](${skillLink(s)}) | ${tableCell(firstSentence(s.description))} | [${s.source}](${repo}) |`;
  });

  return [
    `### ${name}`,
    "",
    "| Skill | Description |",
    "| --- | --- |",
    ...ownRows,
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
 * - `.claude-plugin/marketplace.json` lists the content plugin, the pack plugin, and one wrapper plugin per upstream
 *   skill, named after the skill. A wrapper checks out only the skill's folder at the locked commit, so it cannot pick
 *   up sibling skills or clash with a plugin manifest the source repo ships.
 * - The pack plugin's `plugin.json` depends on the content plugin and every wrapper, so one install brings them all
 *   in at the scope the user picked.
 * - `package.json` gets a `skills` field that pins each upstream skill to its locked commit. `skills sync` reads it in
 *   a project that depends on this package, and links the own skills from the package itself.
 * - `README.md` gets the skill table between its `<!-- skills:start -->` and `<!-- skills:end -->` markers.
 *
 * @param current - The hand-written package.json and README.md that the generated parts go into.
 * @throws {Error} When two plugins or two skills share a name, or the README lacks its markers.
 */
export const render = (
  catalog: Catalog,
  current: { packageJson: { [field: string]: Json }; readme: string },
) => {
  const { name, repo } = catalog;
  const pack = `${name}-pack`;
  const upstream = catalog.upstream.toSorted(byName);

  const wrappers = upstream.map((s) => ({
    name: s.name,
    description: `${firstSentence(s.description)} From ${s.source}.`,
    source: pluginSource(s),
    strict: false,
    skills: ["./"],
  }));

  const pluginClash = firstDuplicate([name, pack, ...upstream.map((s) => s.name)]);

  if (pluginClash !== undefined) {
    throw new Error(`plugin name ${pluginClash} is used twice`);
  }

  const skillClash = firstDuplicate([...catalog.own, ...upstream].map((s) => s.name));

  if (skillClash !== undefined) {
    throw new Error(
      `skill ${skillClash} is both an own skill and an upstream pick; \`skills sync\` installs neither`,
    );
  }

  const packDir = `plugins/${pack}`;
  const packDescription = `${name} plus every curated third-party skill`;

  const marketplace = {
    name,
    owner: { name: repo.owner },
    plugins: [
      {
        name,
        description: `Skills authored in ${repo.owner}/${repo.repo}`,
        source: "./",
      },
      { name: pack, description: packDescription, source: `./${packDir}` },
      ...wrappers,
    ],
  };

  const packPlugin = {
    name: pack,
    description: packDescription,
    dependencies: [name, ...upstream.map((s) => s.name)],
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
    { path: "package.json", content: json({ ...current.packageJson, skills: skillsField }) },
    { path: "README.md", content: replaceBlock(current.readme, readmeTable(catalog)) },
  ] satisfies GeneratedFile[];
};
