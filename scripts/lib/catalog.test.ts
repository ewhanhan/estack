import { describe, expect, it } from "vite-plus/test";
import { z } from "zod";
import type {
  Catalog,
  ExternalMarketplace,
  GeneratedFile,
  Json,
  UpstreamSkill,
} from "./catalog.ts";
import { render } from "./catalog.ts";

const Marketplace = z.object({ plugins: z.array(z.json()) });

const SHA_A = "a".repeat(40);
const SHA_B = "b".repeat(40);
const README = "# estack\n\n<!-- skills:start -->\nold\n<!-- skills:end -->\n\nafter\n";

const upstream = (name: string, source: string, commit = SHA_A) =>
  ({
    name,
    source,
    commit,
    dir: `skills/${name}`,
    description: `${name} upstream.`,
  }) satisfies UpstreamSkill;

const external = (name: string, plugins: string[]) =>
  ({ name, plugins, source: `acme/${name}` }) satisfies ExternalMarketplace;

const catalog = (overrides: Partial<Catalog> = {}) =>
  ({
    name: "estack",
    repo: { owner: "me", repo: "estack" },
    own: [{ name: "vet", description: "Audit a plan | a claim.\nMore detail.", license: "MIT" }],
    experimental: [{ name: "trial", description: "Try a thing. More detail.", license: "MIT" }],
    upstream: [
      upstream("b-skill", "acme/tools", SHA_B),
      upstream("a-skill", "acme/tools"),
      upstream("solo", "Org/Repo.js", SHA_B),
    ],
    marketplaces: [],
    ...overrides,
  }) satisfies Catalog;

const current = {
  packageJson: { name: "estack", version: "1.0.0", license: "MIT", skills: ["stale"] },
  readme: README,
  license: "MIT License\n",
};

const fileAt = (files: GeneratedFile[], path: string) => {
  const file = files.find((f) => f.path === path);

  if (file === undefined) {
    throw new Error(`render produced no ${path}`);
  }

  return file.content;
};

const LicensedPlugins = z.object({
  plugins: z.array(z.object({ name: z.string(), license: z.string().optional() })),
});

const pluginLicense = (files: GeneratedFile[], plugin: string) =>
  LicensedPlugins.parse(JSON.parse(fileAt(files, ".claude-plugin/marketplace.json"))).plugins.find(
    (p) => p.name === plugin,
  )?.license;

const licensed = (...licenses: string[]) =>
  licenses.map((license, index) => ({ name: `skill-${index}`, description: "A skill.", license }));

const jsonFile = (value: Json) => `${JSON.stringify(value, null, 2)}\n`;

describe(render, () => {
  it("lists the content, experimental, and pack plugins, then one wrapper per upstream skill pinned to its locked commit", () => {
    expect(fileAt(render(catalog(), current), ".claude-plugin/marketplace.json")).toBe(
      jsonFile({
        name: "estack",
        owner: { name: "me" },
        plugins: [
          {
            name: "estack",
            description: "Skills authored in me/estack",
            license: "MIT",
            source: "./skills",
            strict: false,
            skills: ["./"],
          },
          {
            name: "estack-experimental",
            description: "Trial skills from me/estack that may change or go away",
            license: "MIT",
            source: "./experimental",
            strict: false,
            skills: ["./"],
          },
          {
            name: "estack-pack",
            description: "estack plus every curated third-party skill and plugin",
            source: "./plugins/estack-pack",
          },
          {
            name: "a-skill",
            description: "a-skill upstream. From acme/tools.",
            source: {
              source: "git-subdir",
              url: "https://github.com/acme/tools.git",
              path: "skills/a-skill",
              sha: SHA_A,
            },
            strict: false,
            skills: ["./"],
          },
          {
            name: "b-skill",
            description: "b-skill upstream. From acme/tools.",
            source: {
              source: "git-subdir",
              url: "https://github.com/acme/tools.git",
              path: "skills/b-skill",
              sha: SHA_B,
            },
            strict: false,
            skills: ["./"],
          },
          {
            name: "solo",
            description: "solo upstream. From Org/Repo.js.",
            source: {
              source: "git-subdir",
              url: "https://github.com/Org/Repo.js.git",
              path: "skills/solo",
              sha: SHA_B,
            },
            strict: false,
            skills: ["./"],
          },
        ],
      }),
    );
  });

  it("makes the pack plugin depend on the content plugin and every wrapper, and leaves out the experimental plugin", () => {
    expect(
      fileAt(render(catalog(), current), "plugins/estack-pack/.claude-plugin/plugin.json"),
    ).toBe(
      jsonFile({
        name: "estack-pack",
        description: "estack plus every curated third-party skill and plugin",
        dependencies: ["estack", "a-skill", "b-skill", "solo"],
      }),
    );
  });

  it("makes the pack depend on each external plugin by its id in its own marketplace, after the wrappers", () => {
    const withExternal = catalog({
      marketplaces: [
        external("zeta-market", ["helper"]),
        external("alpha-market", ["zebra", "aid"]),
      ],
    });

    expect(
      fileAt(render(withExternal, current), "plugins/estack-pack/.claude-plugin/plugin.json"),
    ).toBe(
      jsonFile({
        name: "estack-pack",
        description: "estack plus every curated third-party skill and plugin",
        dependencies: [
          "estack",
          "a-skill",
          "b-skill",
          "solo",
          "aid@alpha-market",
          "helper@zeta-market",
          "zebra@alpha-market",
        ],
      }),
    );
  });

  it("allows cross-marketplace dependencies on each external marketplace, between the owner and the plugins", () => {
    const withExternal = catalog({
      upstream: [],
      marketplaces: [external("zeta-market", ["helper"]), external("alpha-market", ["aid"])],
    });

    expect(fileAt(render(withExternal, current), ".claude-plugin/marketplace.json")).toBe(
      jsonFile({
        name: "estack",
        owner: { name: "me" },
        allowCrossMarketplaceDependenciesOn: ["alpha-market", "zeta-market"],
        plugins: [
          {
            name: "estack",
            description: "Skills authored in me/estack",
            license: "MIT",
            source: "./skills",
            strict: false,
            skills: ["./"],
          },
          {
            name: "estack-experimental",
            description: "Trial skills from me/estack that may change or go away",
            license: "MIT",
            source: "./experimental",
            strict: false,
            skills: ["./"],
          },
          {
            name: "estack-pack",
            description: "estack plus every curated third-party skill and plugin",
            source: "./plugins/estack-pack",
          },
        ],
      }),
    );
  });

  it("leaves the cross-marketplace allowlist out when no external marketplace is given", () => {
    const marketplace: unknown = JSON.parse(
      fileAt(render(catalog(), current), ".claude-plugin/marketplace.json"),
    );

    expect(marketplace).not.toHaveProperty("allowCrossMarketplaceDependenciesOn");
  });

  it("keeps external plugins out of the package.json skills field and the README table, which list skills only", () => {
    const plain = render(catalog(), current);

    const withExternal = render(
      catalog({ marketplaces: [external("tools-market", ["helper"])] }),
      current,
    );

    expect(fileAt(withExternal, "package.json")).toBe(fileAt(plain, "package.json"));
    expect(fileAt(withExternal, "README.md")).toBe(fileAt(plain, "README.md"));
  });

  it("pins each upstream skill in the package.json skills field and keeps every other field", () => {
    expect(fileAt(render(catalog(), current), "package.json")).toBe(
      jsonFile({
        name: "estack",
        version: "1.0.0",
        license: "MIT",
        skills: [
          { source: `acme/tools#${SHA_A}`, skills: ["a-skill"] },
          { source: `acme/tools#${SHA_B}`, skills: ["b-skill"] },
          { source: `Org/Repo.js#${SHA_B}`, skills: ["solo"] },
        ],
      }),
    );
  });

  it("wraps a skill at its repo root with a url source, because git-subdir cannot check out the root", () => {
    const rooted = catalog({
      upstream: [{ ...upstream("rooted", "acme/rooted"), dir: "." }],
    });

    const files = render(rooted, current);

    const { plugins } = Marketplace.parse(
      JSON.parse(fileAt(files, ".claude-plugin/marketplace.json")),
    );

    expect(plugins).toContainEqual({
      name: "rooted",
      description: "rooted upstream. From acme/rooted.",
      source: { source: "url", url: "https://github.com/acme/rooted.git", sha: SHA_A },
      strict: false,
      skills: ["./"],
    });
    expect(fileAt(files, "README.md")).toContain(
      `| [rooted](https://github.com/acme/rooted/tree/${SHA_A}) | rooted upstream. |`,
    );
  });

  it("lists skills that share a source and commit under one skills-field entry", () => {
    const shared = catalog({
      upstream: [upstream("c-skill", "acme/tools"), upstream("a-skill", "acme/tools")],
    });

    expect(fileAt(render(shared, current), "package.json")).toBe(
      jsonFile({
        name: "estack",
        version: "1.0.0",
        license: "MIT",
        skills: [{ source: `acme/tools#${SHA_A}`, skills: ["a-skill", "c-skill"] }],
      }),
    );
  });

  it("writes the README table between the markers and leaves the rest of the README alone", () => {
    const readme = fileAt(render(catalog(), current), "README.md");

    expect(readme).toMatch(/^# estack\n\n<!-- skills:start -->\n\n### estack\n/u);
    expect(readme).toMatch(/\n\n<!-- skills:end -->\n\nafter\n$/u);
    expect(readme).not.toContain("old");
  });

  it("summarizes each skill by its first sentence and links upstream skills at the locked commit", () => {
    const readme = fileAt(render(catalog(), current), "README.md");

    expect(readme).toContain(String.raw`| [vet](./skills/vet) | Audit a plan \| a claim. |`);
    expect(readme).toContain("| [trial](./experimental/trial) | Try a thing. |");
    expect(readme).toContain(
      `| [solo](https://github.com/Org/Repo.js/tree/${SHA_B}/skills/solo) | solo upstream. | [Org/Repo.js](https://github.com/Org/Repo.js) |`,
    );
  });

  it("gives each folder plugin the licenses of its own skills only", () => {
    const files = render(
      catalog({
        own: licensed("MIT", "Apache-2.0"),
        experimental: [{ name: "trial", description: "Try a thing.", license: "CC-BY-4.0" }],
      }),
      current,
    );

    expect(pluginLicense(files, "estack")).toBe("MIT AND Apache-2.0");
    expect(pluginLicense(files, "estack-experimental")).toBe("MIT AND CC-BY-4.0");
  });

  it("gives package.json the content plugin's license, because the package ships only those skills", () => {
    const files = render(
      catalog({
        own: licensed("Apache-2.0"),
        experimental: [{ name: "trial", description: "Try a thing.", license: "CC-BY-4.0" }],
      }),
      { ...current, packageJson: { name: "estack", license: "stale", version: "1.0.0" } },
    );

    expect(fileAt(files, "package.json")).toMatch(
      /^\{\n {2}"name": "estack",\n {2}"license": "MIT AND Apache-2\.0",\n {2}"version": "1\.0\.0",/u,
    );
  });

  it.each([
    ["no skills", [], "MIT"],
    ["a repeated license", ["MIT", "MIT"], "MIT"],
    [
      "licenses that share a term",
      ["CC-BY-4.0", "CC-BY-3.0 AND CC-BY-4.0"],
      "MIT AND CC-BY-3.0 AND CC-BY-4.0",
    ],
    ["a choice of licenses", ["MIT OR Apache-2.0"], "MIT AND (MIT OR Apache-2.0)"],
    [
      "a choice inside a combination",
      ["(MIT OR Apache-2.0) AND CC-BY-4.0"],
      "MIT AND (MIT OR Apache-2.0) AND CC-BY-4.0",
    ],
    [
      "a later version and an exception",
      ["GPL-2.0+ WITH Classpath-exception-2.0"],
      "MIT AND GPL-2.0+ WITH Classpath-exception-2.0",
    ],
  ])("combines %s into one SPDX expression", (_case, licenses, expected) => {
    const files = render(catalog({ own: licensed(...licenses) }), current);

    expect(pluginLicense(files, "estack")).toBe(expected);
  });

  it("copies the license into each own skill folder, because a plugin ships only its folder", () => {
    const files = render(catalog(), current);

    expect(fileAt(files, "skills/LICENSE")).toBe("MIT License\n");
    expect(fileAt(files, "experimental/LICENSE")).toBe("MIT License\n");
  });

  it("renders the same files when run on its own output", () => {
    const once = render(catalog(), current);
    const again = render(catalog(), { ...current, readme: fileAt(once, "README.md") });

    expect(again).toStrictEqual(once);
  });

  it.each([
    [
      "a content plugin named like an upstream skill",
      catalog({ name: "solo" }),
      README,
      "plugin name solo is used twice",
    ],
    [
      "an external plugin named like an upstream skill",
      catalog({ marketplaces: [external("tools-market", ["solo"])] }),
      README,
      "plugin name solo is used twice",
    ],
    [
      "two external plugins with one name in different marketplaces",
      catalog({
        marketplaces: [external("one-market", ["twin"]), external("two-market", ["twin"])],
      }),
      README,
      "plugin name twin is used twice",
    ],
    [
      "an own skill named like an upstream pick",
      catalog({ own: [{ name: "solo", description: "Mine.", license: "MIT" }] }),
      README,
      "skill name solo is used twice",
    ],
    [
      "a skill that is both stable and experimental",
      catalog({ experimental: [{ name: "vet", description: "Mine.", license: "MIT" }] }),
      README,
      "skill name vet is used twice",
    ],
    [
      "an upstream skill named like the experimental plugin",
      catalog({ upstream: [upstream("estack-experimental", "acme/tools")] }),
      README,
      "plugin name estack-experimental is used twice",
    ],
    [
      "a README without markers",
      catalog(),
      "# estack\n",
      "README.md needs <!-- skills:start --> and <!-- skills:end -->",
    ],
    [
      "a README with the markers swapped",
      catalog(),
      "<!-- skills:end -->\n<!-- skills:start -->\n",
      "in that order",
    ],
  ])("refuses %s", (_case, input, readme, message) => {
    expect(() => render(input, { ...current, readme })).toThrow(message);
  });
});
