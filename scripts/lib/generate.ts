import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { render } from "./catalog.ts";
import { REPO_ROOT, loadRepo, readIfExists } from "./load.ts";

/**
 * Renders the files derived from the skill catalog and compares them with the files on disk. In "write" mode it
 * writes each file that differs; in "check" mode it writes nothing.
 *
 * @throws {Error} In "check" mode, an error that names every out-of-date file.
 */
export const generate = async (mode: "write" | "check") => {
  const { catalog, packageJson, readme, license } = await loadRepo();
  const files = render(catalog, { packageJson, readme, license });

  const current = await Promise.all(
    files.map(async (file) => await readIfExists(path.join(REPO_ROOT, file.path))),
  );

  const stale = files.filter((file, i) => current[i] !== file.content);

  if (mode === "check") {
    if (stale.length > 0) {
      throw new Error(
        `out of date, run \`vp run gen\`: ${stale.map((file) => file.path).join(", ")}`,
      );
    }

    console.log("✓ generated files are up to date");

    return;
  }

  await Promise.all(
    stale.map(async (file) => {
      const target = path.join(REPO_ROOT, file.path);
      await mkdir(path.dirname(target), { recursive: true });
      await writeFile(target, file.content);
      console.log(`wrote ${file.path}`);
    }),
  );

  if (stale.length === 0) {
    console.log("✓ nothing to write");
  }
};
