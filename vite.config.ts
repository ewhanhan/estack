import antiSlop from "ultracite/oxlint/anti-slop";
import core from "ultracite/oxlint/core";
import { selectJsPlugins } from "ultracite/oxlint/js-plugins";
import landmines from "ultracite/oxlint/landmines";
import vitest from "ultracite/oxlint/vitest";
import { defineConfig } from "vite-plus";
import type { ViteUserConfig } from "vite-plus";
import { configDefaults } from "vite-plus/test/config";

// WARNING: formatting skill folders rewrites shipped content and breaks the upstream lock hashes.
const skillContent = ["upstream/**", "skills/**", "experimental/**"];

// WARNING: gen writes plugin manifests in JSON.stringify layout and compares bytes, so oxfmt must not collapse their arrays.
const pluginManifests = ["**/.claude-plugin/*.json"];

const config: ViteUserConfig = defineConfig({
  staged: {
    "*": "vp check --fix",
  },
  lint: {
    extends: [core, vitest, antiSlop, landmines, selectJsPlugins(["sonarjs"])],
    categories: {
      correctness: "error",
      nursery: "error",
      pedantic: "error",
      perf: "error",
      restriction: "error",
      style: "error",
      suspicious: "error",
    },
    env: { node: true },
    ignorePatterns: [...core.ignorePatterns, ...skillContent],
    options: {
      reportUnusedDisableDirectives: "error",
      typeAware: true,
      typeCheck: true,
    },
    rules: {
      "import/no-default-export": "error",
      "max-depth": "error",
      "no-implicit-coercion": "error",
      "unicorn/explicit-length-check": "error",
      "unicorn/no-process-exit": "error",
      "unicorn/prefer-top-level-await": "error",
    },
    overrides: [
      {
        files: ["vite.config.ts"],
        rules: { "import/no-default-export": "off" },
      },
      {
        // WARNING: padding-around-all repeats every other padding rule's report, and "off" has no effect here unless this override names the plugin.
        files: ["**/*.test.ts"],
        plugins: ["vitest"],
        rules: { "vitest/padding-around-all": "off" },
      },
    ],
  },
  fmt: {
    ignorePatterns: [...skillContent, ...pluginManifests, "**/*.md", "**/*.mdx"],
  },
  test: {
    exclude: [...configDefaults.exclude, ...skillContent],
  },
});

export default config;
