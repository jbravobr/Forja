// The configuration the Forja runs StrykerJS with. The project has no file of it and none is
// written there: the adapter names this file on the command line and says the rest through the
// environment.
//
// FORJA_MUTATION_RUNNER: "vitest" or "jest", what runs the tests of the project.
// FORJA_MUTATE: a JSON list of "file:first-last", the lines of the attempt. StrykerJS makes the
//   mutants that lie whole inside one of those runs of lines. Without it, the mutants of the
//   files StrykerJS takes for the code of a project.
// FORJA_MUTATION_REPORT: where the report goes, relative to the directory of the project.
// FORJA_MUTATION_SCRATCH: a directory outside the project for the originals of the files.
//   Without it they are kept in a folder beside the files of the project.
// FORJA_MUTATION_WORKERS: how many test runners at once; without it, StrykerJS decides.
const env = process.env;
const workers = Number.parseInt(env.FORJA_MUTATION_WORKERS ?? "", 10);
const runner = env.FORJA_MUTATION_RUNNER === "vitest" ? "vitest" : "jest";
// The guess each runner makes of the tests of a file goes by what each test imports, and misses
// the test that reaches the code another way: the coverage below already says which tests to run.
const ofTheRunner = {
  jest: { jest: { enableFindRelatedTests: false } },
  vitest: { vitest: { related: false } },
};

export default {
  testRunner: runner,
  // Only the runner of the project is loaded. StrykerJS would load every plugin beside it, and
  // the one of Vitest loads Vitest itself, which a project of Jest has no use for.
  plugins: [`@stryker-mutator/${runner}-runner`],
  ...ofTheRunner[runner],
  ...(env.FORJA_MUTATE ? { mutate: JSON.parse(env.FORJA_MUTATE) } : {}),
  // The directory StrykerJS runs in is a copy the Forja made and throws away, so the files are
  // changed where they are. A sandbox of its own would have to hold the installed packages, and
  // StrykerJS does not find them when they are a link, as they are in every worktree.
  inPlace: true,
  // not a hidden folder: on Windows Jest finds no test under one
  tempDirName: env.FORJA_MUTATION_SCRATCH ?? "forja-stryker-tmp",
  cleanTempDir: "always",
  reporters: ["json"],
  jsonReporter: { fileName: env.FORJA_MUTATION_REPORT },
  // only the tests that run a mutant judge it
  coverageAnalysis: "perTest",
  // The operator families of the method are AOR, LCR, ROR, UOI and SBR. What StrykerJS has
  // beyond them is not made.
  mutator: {
    excludedMutations: [
      "StringLiteral",
      "ArrayDeclaration",
      "ObjectLiteral",
      "Regex",
      "MethodExpression",
      "OptionalChaining",
      "ArrowFunction",
    ],
  },
  // no score decides anything: a mutant that lives is a finding
  thresholds: { high: 80, low: 60, break: null },
  // ten times the tests without a mutant, as where the Forja runs the mutants itself
  timeoutFactor: 10,
  ...(workers > 0 ? { concurrency: workers } : {}),
  allowConsoleColors: false,
  logLevel: "info",
};
