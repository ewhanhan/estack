import { parseArgs } from "node:util";
import { EXPERIMENTAL_DIR, OWN_SKILLS_DIR } from "./lib/catalog.ts";
import { checkContent } from "./lib/content.ts";
import { loadOwnSkills } from "./lib/load.ts";

const USAGE = `Usage: vpx scripts/check-skills.ts

Checks every own skill: each folder in skills/ and experimental/ needs a
SKILL.md whose frontmatter name matches the folder, whose description is not
empty and has at most 1024 characters, and whose metadata names an author.
Metadata values must be strings, and a license must be an SPDX license
expression such as MIT. A skill whose metadata.source starts with "Adapted
from", in any letter case, also needs a license. An experimental skill, and
no other, sets metadata.internal to "true", which keeps it out of
\`skills add --skill '*'\`.

Each relative Markdown link must point at a file in the same skill. A SKILL.md
over 500 lines, or a Markdown file over 40000 characters, gets a warning,
which does not fail the check. A test file, such as test_*.py or *.test.ts,
fails it unless it is in assets/, because installs copy the skill's folder.
Files in a skill's evals/ are not checked.
Needs no network and no upstream install, so it runs on a fresh clone.

Options:
  -h, --help  Print this help.`;

const checkSkills = async () => {
  const dirs = [OWN_SKILLS_DIR, EXPERIMENTAL_DIR];
  const loaded = await Promise.allSettled(dirs.map(async (dir) => await loadOwnSkills(dir)));
  const reports = await Promise.all(dirs.map(async (dir) => await checkContent(dir)));

  for (const warning of reports.flatMap((r) => r.warnings)) {
    console.warn(`⚠ ${warning}`);
  }

  const errors = [
    ...loaded.flatMap((r) =>
      r.status === "rejected"
        ? [r.reason instanceof Error ? r.reason.message : String(r.reason)]
        : [],
    ),
    ...reports.flatMap((r) => r.errors),
  ];

  if (errors.length > 0) {
    throw new Error(errors.join("\n"));
  }

  const count = loaded.flatMap((r) => (r.status === "fulfilled" ? r.value : [])).length;
  console.log(`✓ ${count} skills valid`);
};

try {
  const { values } = parseArgs({
    options: { help: { type: "boolean", short: "h", default: false } },
    strict: true,
  });

  if (values.help) {
    console.log(USAGE);
  } else {
    await checkSkills();
  }
} catch (error) {
  console.error(`check-skills: ${error instanceof Error ? error.message : String(error)}`);
  process.exitCode = 1;
}
