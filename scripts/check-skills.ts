import { parseArgs } from "node:util";
import { loadOwnSkills } from "./lib/load.ts";

const USAGE = `Usage: vpx scripts/check-skills.ts

Checks every own skill: each folder in skills/ needs a SKILL.md whose
frontmatter name matches the folder, whose description is not empty, and
whose metadata names an author. Metadata values must be strings, and a
license must be an SPDX license expression such as MIT. A skill whose
metadata.source starts with "Adapted from", in any letter case, also needs
a license.
Needs no network and no upstream install, so it runs on a fresh clone.

Options:
  -h, --help  Print this help.`;

try {
  const { values } = parseArgs({
    options: { help: { type: "boolean", short: "h", default: false } },
    strict: true,
  });

  if (values.help) {
    console.log(USAGE);
  } else {
    const skills = await loadOwnSkills();
    console.log(`✓ ${skills.length} skills valid`);
  }
} catch (error) {
  console.error(`check-skills: ${error instanceof Error ? error.message : String(error)}`);
  process.exitCode = 1;
}
