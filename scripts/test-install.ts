import { execFileSync } from "node:child_process";
import {
  copyFileSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { parseArgs } from "node:util";
import { z } from "zod";
import { EXPERIMENTAL_DIR, OWN_SKILLS_DIR } from "./lib/catalog.ts";
import type { Catalog, Json } from "./lib/catalog.ts";
import { REPO_ROOT, SKILLS_BIN, loadRepo } from "./lib/load.ts";

const COMMAND_TIMEOUT_MINUTES = 10;
const PACKAGE_JSON = "package.json";
const CLAUDE_IN_USE_MARKER = ".in_use";

const USAGE = `Usage: vpx scripts/test-install.ts [--live] [--keep]

Installs a snapshot of the working tree the three ways people install estack,
and checks that every skill lands where it should:

  skills add     \`skills add <repo>\` installs exactly the stable own skills,
                 and installs an experimental skill when asked for it by name.
  skills sync    A project with estack as a git devDependency gets the own
                 skills from the installed package and every upstream skill
                 at the commit upstream/skills-lock.json pins.
  claude plugin  With the snapshot and each marketplace in
                 upstream/marketplaces.json added, installing the pack at
                 project scope installs every plugin at that scope, the
                 third-party plugins from those marketplaces included, and
                 leaves out the experimental plugin. Each one loads, and each
                 wrapper exposes only its own skill. The own plugins, with the
                 experimental one added by hand, copy only their skill folder.

The snapshot is one git commit of the tracked and unignored files, which is
what a consumer fetches after you push. Routes run one at a time because they
share the skills CLI cache and the pnpm store. A command that runs longer
than ${COMMAND_TIMEOUT_MINUTES} minutes fails its route. Needs git, pnpm, claude, and
network access to GitHub and the npm registry. Telemetry of the skills CLI is off.

With --live, the routes install what GitHub serves instead of the snapshot,
the way the README tells people to: \`npx skills@latest\`, the newest skills
release that pnpm accepts, and the claude on PATH. This finds breakage that
no commit here caused, such as a new skills CLI release. The checkout says
what to expect, so its HEAD must be the commit GitHub serves.

The first line of output names the temp directory. A failed or interrupted
run leaves it in place.

Options:
  --live      Install from GitHub with the latest skills CLI. Needs npx.
  --keep      Keep the temp directory even when every route passes.
  -h, --help  Print this help.`;

const NO_TELEMETRY = { DISABLE_TELEMETRY: "1", DO_NOT_TRACK: "1" };

const ConsumerLock = z.object({
  skills: z.record(
    z.string(),
    z.object({ source: z.string(), sourceType: z.string(), commit: z.string().optional() }),
  ),
});

const PluginList = z.array(
  z.object({
    id: z.string(),
    scope: z.string(),
    installPath: z.string().optional(),
    errors: z.array(z.string()).optional(),
  }),
);

const SkillsPackage = z.object({ version: z.string() });

const SpawnFailure = z.object({
  code: z.unknown().optional(),
  stdout: z.string().optional(),
  stderr: z.string().optional(),
});

interface Source {
  repo: string;
  dependency: string;
  skillsCli: { command: string; args: string[] };
  skillsVersion: string;
}

interface Route {
  catalog: Catalog;
  source: Source;
  snapshot: string;
  dir: string;
}

const run = (cwd: string, command: string, args: string[], env: Record<string, string> = {}) => {
  console.log(`$ ${[command, ...args].join(" ")}`);

  try {
    return execFileSync(command, args, {
      cwd,
      encoding: "utf-8",
      env: { ...process.env, ...NO_TELEMETRY, ...env },
      maxBuffer: 64 * 1024 * 1024,
      stdio: ["ignore", "pipe", "pipe"],
      timeout: COMMAND_TIMEOUT_MINUTES * 60 * 1000,
    });
  } catch (error) {
    const failure = SpawnFailure.safeParse(error);
    const { code, stdout = "", stderr = "" } = failure.success ? failure.data : {};

    if (code === "ENOENT") {
      throw new Error(`${command} is not installed or not on PATH, or ${cwd} is missing`, {
        cause: error,
      });
    }

    const printed = [stdout, stderr].filter((text) => text.trim() !== "").join("\n");

    const shown = `\`${command} ${args.join(" ")}\``;

    const headline =
      code === "ETIMEDOUT"
        ? `${shown} did not finish within ${COMMAND_TIMEOUT_MINUTES} minutes in ${cwd}, and processes it started may still be running`
        : `${shown} failed in ${cwd}`;

    throw new Error(`${headline}\n${printed}`.trimEnd(), { cause: error });
  }
};

const readJson = <T>(schema: z.ZodType<T>, file: string) =>
  schema.parse(JSON.parse(readFileSync(file, "utf-8")));

const gitFiles = (...flags: string[]) => {
  const output = run(REPO_ROOT, "git", ["ls-files", "-z", ...flags]);

  return output.split("\0").filter((file) => file !== "");
};

const takeSnapshot = (target: string) => {
  const deleted = new Set(gitFiles("--deleted"));
  const files = gitFiles("--cached", "--others", "--exclude-standard");

  for (const file of files.filter((f) => !deleted.has(f))) {
    mkdirSync(path.dirname(path.join(target, file)), { recursive: true });
    copyFileSync(path.join(REPO_ROOT, file), path.join(target, file));
  }

  run(target, "git", ["init", "--quiet"]);
  run(target, "git", ["add", "--all"]);
  run(target, "git", [
    "-c",
    "user.name=estack",
    "-c",
    "user.email=estack@example.invalid",
    "-c",
    "commit.gpgsign=false",
    "commit",
    "--quiet",
    "--message",
    "snapshot",
  ]);
};

const snapshotSource = (snapshot: string) =>
  ({
    repo: snapshot,
    dependency: `git+file://${snapshot}`,
    skillsCli: { command: SKILLS_BIN, args: [] },
    skillsVersion: readJson(
      SkillsPackage,
      path.join(REPO_ROOT, "node_modules", "skills", PACKAGE_JSON),
    ).version,
  }) satisfies Source;

const liveSource = ({ repo: { owner, repo } }: Catalog) => {
  const slug = `${owner}/${repo}`;
  const refs = run(REPO_ROOT, "git", ["ls-remote", `https://github.com/${slug}`, "HEAD"]);
  const [served] = refs.split("\t");
  const head = run(REPO_ROOT, "git", ["rev-parse", "HEAD"]).trim();
  const inputs = [OWN_SKILLS_DIR, EXPERIMENTAL_DIR, "upstream", PACKAGE_JSON];
  const changed = run(REPO_ROOT, "git", ["status", "--porcelain", "--", ...inputs]).trimEnd();

  if (head !== served) {
    throw new Error(`--live needs a checkout of ${served}, which GitHub serves; HEAD is ${head}`);
  }

  if (changed !== "") {
    throw new Error(`--live needs a checkout without changes to what it installs:\n${changed}`);
  }

  return {
    repo: slug,
    dependency: `github:${slug}`,
    skillsCli: { command: "npx", args: ["--yes", "skills@latest"] },
    skillsVersion: "latest",
  } satisfies Source;
};

const newProject = (dir: string, name: string, fields: { [key: string]: Json } = {}) => {
  const project = path.join(dir, name);

  mkdirSync(project, { recursive: true });
  writeFileSync(
    path.join(project, PACKAGE_JSON),
    `${JSON.stringify({ name, private: true, ...fields }, null, 2)}\n`,
  );

  return project;
};

const installedSkills = (project: string) => readdirSync(path.join(project, ".agents", "skills"));

const compareNames = (what: string, actual: string[], expected: string[]) => {
  const missing = expected.filter((name) => !actual.includes(name));
  const unexpected = actual.filter((name) => !expected.includes(name));

  return [
    ...(missing.length > 0 ? [`${what} is missing ${missing.join(", ")}`] : []),
    ...(unexpected.length > 0 ? [`${what} has unexpected ${unexpected.join(", ")}`] : []),
  ];
};

const skillsAdd = ({ catalog, source, dir }: Route) => {
  const { command, args } = source.skillsCli;

  const add = (consumer: string, skill: string, expected: string[]) => {
    const project = newProject(dir, consumer);

    run(project, command, [
      ...args,
      "add",
      source.repo,
      "--skill",
      skill,
      "--agent",
      "universal",
      "--yes",
    ]);

    return compareNames(`skills add --skill ${skill}`, installedSkills(project), expected);
  };

  console.log(`skills ${run(newProject(dir, "version"), command, [...args, "--version"]).trim()}`);

  return [
    ...add(
      "consumer",
      "*",
      catalog.own.map((s) => s.name),
    ),
    ...catalog.experimental.flatMap(({ name }) => add(`consumer-${name}`, name, [name])),
  ];
};

const skillsSync = ({ catalog, source, dir }: Route) => {
  const project = newProject(dir, "consumer", {
    devDependencies: { [catalog.name]: source.dependency, skills: source.skillsVersion },
  });

  run(project, "pnpm", ["install"]);
  console.log(`skills ${run(project, "pnpm", ["exec", "skills", "--version"]).trim()}`);
  run(project, "pnpm", [
    "exec",
    "skills",
    "sync",
    "--agent",
    "universal",
    "--yes",
    "--no-frozen-lockfile",
  ]);

  const lock = readJson(ConsumerLock, path.join(project, "skills-lock.json"));

  const unlinked = catalog.own.flatMap(({ name }) => {
    const entry = lock.skills[name];

    return entry?.sourceType === "node_modules" && entry.source === catalog.name
      ? []
      : [`skills sync did not link ${name} from the installed ${catalog.name} package`];
  });

  const unpinned = catalog.upstream.flatMap(({ name, commit }) => {
    const locked = lock.skills[name]?.commit;

    return locked === commit
      ? []
      : [`skills sync installed ${name} at ${locked ?? "no commit"}, expected ${commit}`];
  });

  return [
    ...compareNames(
      "skills sync",
      installedSkills(project),
      [...catalog.own, ...catalog.upstream].map((s) => s.name),
    ),
    ...unlinked,
    ...unpinned,
  ];
};

const loadedSkills = (details: string) => {
  const line = details.split("\n").find((l) => l.trimStart().startsWith("Skills ("));

  if (line === undefined) {
    throw new Error(`claude plugin details printed no "Skills (" line:\n${details}`);
  }

  return line
    .slice(line.indexOf(")") + 1)
    .split(",")
    .map((name) => name.trim())
    .filter((name) => name !== "");
};

const claudePlugin = ({ catalog, source, snapshot, dir }: Route) => {
  const project = newProject(dir, "consumer");
  const env = { CLAUDE_CONFIG_DIR: path.join(dir, "claude-config") };
  const claude = (...args: string[]) => run(project, "claude", ["plugin", ...args], env);
  const pack = `${catalog.name}-pack`;
  const experimental = `${catalog.name}-experimental`;
  const listPlugins = () => PluginList.parse(JSON.parse(claude("list", "--json")));

  console.log(`claude ${run(project, "claude", ["--version"], env).trim()}`);
  run(project, "git", ["init", "--quiet"]);

  for (const marketplace of [source.repo, ...catalog.marketplaces.map((m) => m.source)]) {
    claude("marketplace", "add", marketplace);
  }

  claude("install", `${pack}@${catalog.name}`, "--scope", "project");

  const afterPack = listPlugins();

  claude("install", `${experimental}@${catalog.name}`, "--scope", "project");

  const listed = listPlugins();

  const loadProblems = (id: string) => {
    const entry = listed.find((p) => p.id === id);

    if (entry === undefined) {
      return [`${id} is not installed`];
    }

    if (entry.scope !== "project") {
      return [`${id} is installed at ${entry.scope} scope, expected project`];
    }

    if (entry.errors !== undefined && entry.errors.length > 0) {
      return [`${id} failed to load: ${entry.errors.join("; ")}`];
    }

    return [];
  };

  const fromPack = [
    { plugin: catalog.name, skills: catalog.own.map((s) => s.name) },
    { plugin: pack, skills: [] },
    ...catalog.upstream.map((s) => ({ plugin: s.name, skills: [s.name] })),
  ];

  const expected = [
    ...fromPack,
    { plugin: experimental, skills: catalog.experimental.map((s) => s.name) },
  ];

  const problems = expected.flatMap(({ plugin, skills }) => {
    const id = `${plugin}@${catalog.name}`;
    const failed = loadProblems(id);

    return failed.length > 0
      ? failed
      : compareNames(id, loadedSkills(claude("details", id)), skills);
  });

  const externalProblems = catalog.marketplaces.flatMap((m) =>
    m.plugins.flatMap((plugin) => loadProblems(`${plugin}@${m.name}`)),
  );

  const strayFiles = [
    { plugin: catalog.name, folder: OWN_SKILLS_DIR },
    { plugin: experimental, folder: EXPERIMENTAL_DIR },
  ].flatMap(({ plugin, folder }) => {
    const id = `${plugin}@${catalog.name}`;
    const installPath = listed.find((p) => p.id === id)?.installPath;

    return installPath === undefined
      ? [`${id} has no install path`]
      : compareNames(
          `${id} folder`,
          readdirSync(installPath).filter((entry) => entry !== CLAUDE_IN_USE_MARKER),
          readdirSync(path.join(snapshot, folder)),
        );
  });

  return [
    ...compareNames(
      "claude plugin list",
      afterPack.map((p) => p.id).filter((id) => id.endsWith(`@${catalog.name}`)),
      fromPack.map(({ plugin }) => `${plugin}@${catalog.name}`),
    ),
    ...problems,
    ...strayFiles,
    ...externalProblems,
  ];
};

const ROUTES = {
  "skills add": skillsAdd,
  "skills sync": skillsSync,
  "claude plugin": claudePlugin,
};

const check = (route: string, test: (context: Route) => string[], context: Route) => {
  console.log(`\n== ${route}`);

  let problems: string[];

  try {
    problems = test(context);
  } catch (error) {
    problems = [error instanceof Error ? error.message : String(error)];
  }

  console.log(problems.length === 0 ? `✓ ${route}` : problems.map((p) => `✗ ${p}`).join("\n"));

  return problems.length === 0;
};

const main = async ({ keep, live }: { keep: boolean; live: boolean }) => {
  const { catalog } = await loadRepo();
  const work = mkdtempSync(path.join(tmpdir(), "estack-install-"));
  const snapshot = path.join(work, "snapshot");

  console.log(`working in ${work}`);

  let passed = false;

  try {
    takeSnapshot(snapshot);

    const source = live ? liveSource(catalog) : snapshotSource(snapshot);

    const results = Object.entries(ROUTES).map(([route, test]) =>
      check(route, test, {
        catalog,
        source,
        snapshot,
        dir: path.join(work, route.replaceAll(" ", "-")),
      }),
    );

    passed = !results.includes(false);
  } finally {
    if (keep || !passed) {
      console.log(`\nkept ${work}`);
    } else {
      rmSync(work, { recursive: true, force: true });
    }
  }

  if (!passed) {
    throw new Error("some install routes failed; see the ✗ lines above");
  }
};

try {
  const { values } = parseArgs({
    options: {
      live: { type: "boolean", default: false },
      keep: { type: "boolean", default: false },
      help: { type: "boolean", short: "h", default: false },
    },
    strict: true,
  });

  if (values.help) {
    console.log(USAGE);
  } else {
    await main(values);
  }
} catch (error) {
  console.error(`test-install: ${error instanceof Error ? error.message : String(error)}`);
  process.exitCode = 1;
}
