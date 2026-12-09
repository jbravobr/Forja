// The rules the Forja checks a JavaScript or TypeScript project with when the project does not
// depend on ESLint: the sets ESLint and typescript-eslint themselves recommend, and nothing else.
// It runs from the project's directory and lives beside the packages it loads.
import { readFileSync } from "node:fs";

import js from "@eslint/js";
import globals from "globals";
import tseslint from "typescript-eslint";

const scripts = ["**/*.js", "**/*.jsx", "**/*.mjs", "**/*.cjs"];
const typed = ["**/*.ts", "**/*.tsx", "**/*.mts", "**/*.cts"];

// ESLint reads a ``.js`` file as a module unless told otherwise; Node reads it as the package says.
function packageType() {
  try {
    const declared = JSON.parse(readFileSync("package.json", "utf8")).type;
    return declared === "module" ? "module" : "commonjs";
  } catch {
    return "commonjs";
  }
}

// Nothing says where a file of the project runs: the names Node, a browser and the two test
// runners give are all known, so that a name is "not defined" only when nothing defines it.
const known = { ...globals.node, ...globals.browser, ...globals.jest, ...globals.vitest };

export default [
  { ignores: ["**/dist/**", "**/build/**", "**/coverage/**"] },
  // every file, TypeScript too: typescript-eslint then takes back, in its files, the rules the
  // compiler already answers for
  { ...js.configs.recommended, files: [...scripts, ...typed] },
  {
    files: scripts,
    languageOptions: { globals: known, parserOptions: { ecmaFeatures: { jsx: true } } },
  },
  { files: ["**/*.js", "**/*.jsx"], languageOptions: { sourceType: packageType() } },
  ...tseslint.configs.recommended.map((config) => ({ ...config, files: typed })),
];
