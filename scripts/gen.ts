import { parseArgs } from "node:util";
import { generate } from "./lib/generate.ts";

const USAGE = `Usage: vpx scripts/gen.ts [--check]

Regenerates the files derived from the skill catalog: the plugin marketplace,
the pack plugin's dependencies, the package.json skills and license fields,
the README skill table, and the LICENSE copies in skills/ and experimental/.
Reads package.json, LICENSE, the skills in both folders,
upstream/skills-lock.json with the pristine copies under upstream/.agents,
and upstream/marketplaces.json. On a fresh clone, run \`vp exec skills install\` in
upstream/ first.

Options:
  --check     Exit 1 when a generated file is out of date, instead of writing it.
  -h, --help  Print this help.`;

try {
  const { values } = parseArgs({
    options: {
      check: { type: "boolean", default: false },
      help: { type: "boolean", short: "h", default: false },
    },
    strict: true,
  });

  if (values.help) {
    console.log(USAGE);
  } else {
    await generate(values.check ? "check" : "write");
  }
} catch (error) {
  console.error(`gen: ${error instanceof Error ? error.message : String(error)}`);
  process.exitCode = 1;
}
