import { execFileSync } from "node:child_process";
import path from "node:path";
import { parseArgs } from "node:util";
import { generate } from "./lib/generate.ts";
import { REPO_ROOT, SKILLS_BIN } from "./lib/load.ts";

const USAGE = `Usage: vpx scripts/update-upstream.ts [--source <source>] [skill...]

Moves the third-party skills in upstream/ to the latest commit of their source
with \`skills update -p\`, then regenerates the files derived from the skill
catalog, as \`vp run gen\` does. Skills that a source adds later are not
installed; add each one you want with \`skills add\`.

Arguments:
  skill              Update only the named skills.

Options:
  --source <source>  Update only the skills from this source, such as docker/skills.
  -h, --help         Print this help.`;

const update = (skills: string[], source: string | undefined) => {
  const filters = [...(source === undefined ? [] : ["--source", source]), ...skills];

  execFileSync(SKILLS_BIN, ["update", "--project", ...filters], {
    cwd: path.join(REPO_ROOT, "upstream"),
    stdio: "inherit",
  });
};

try {
  const { values, positionals } = parseArgs({
    options: {
      source: { type: "string" },
      help: { type: "boolean", short: "h", default: false },
    },
    allowPositionals: true,
    strict: true,
  });

  if (values.help) {
    console.log(USAGE);
  } else {
    update(positionals, values.source);
    await generate("write");
  }
} catch (error) {
  console.error(`update-upstream: ${error instanceof Error ? error.message : String(error)}`);
  process.exitCode = 1;
}
