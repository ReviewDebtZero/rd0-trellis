export const REPO = "https://github.com/ReviewDebtZero/rd0-trellis";
export const JINX = "https://rd0-jinx.netlify.app";
export const PIP_INSTALL = "pip install rd0-trellis";
export const AIDEV = "https://huggingface.co/datasets/hao-li/AIDev";

export const PAPERS = {
  bench: `${REPO}/blob/main/research/paper/bench/main.pdf`,
  prereg: `${REPO}/blob/main/research/experiments/lint_slop/PREREG.md`,
  lintslop: `${REPO}/blob/main/research/experiments/lint_slop/RESULTS.md`,
  benchvideo: `${REPO}/blob/main/assets/video/bench.mp4`,
  workshop: `${REPO}/blob/main/research/paper/workshop/main.pdf`,
  research: `${REPO}/blob/main/research/README.md`,
  claims: `${REPO}/blob/main/research/paper/CLAIMS.md`,
  guide: `${REPO}/blob/main/docs/USERS_GUIDE.md`,
};

/** Instruction files `trellis audit` reads. */
export const FILES = ["AGENTS.md", "CLAUDE.md", ".cursor/rules", "copilot-instructions.md", "GEMINI.md", ".windsurfrules"];

export const ACTION_YAML = `name: trellis
on:
  pull_request_target:
    types: [opened, reopened, synchronize, edited]
permissions:
  contents: read
  pull-requests: write
  issues: write
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: ReviewDebtZero/rd0-trellis@main`;

export const TOML = `# trellis.toml
[trellis.rules]
commented-out-code = "error"

[trellis.scope]
protect = ["src/generated/**"]

[[rule]]
id = "no-useeffect"
pattern = '\\buseEffect\\s*\\('
paths = ["src/**/*.tsx"]
message = "Product code does not call useEffect."
fix = "Use the useSyncedState hook from src/hooks."
level = "error"`;

/** Real output on packages/rd0-trellis/examples. */
export const AUDIT_OUTPUT = `$ trellis audit examples/repo
AGENTS.md: 13 rules. 1 enforced by a check, 9 could be (10 of 13 are checkable), 3 are judgment calls.

Not enforced, but a check can do it (9):
  AGENTS.md:5   Do not use \`any\`. Model the type or use \`unknown\`.        [eslint: @typescript-eslint/no-explicit-any]
  AGENTS.md:7   Use \`useSyncedState\` instead of \`useEffect\` ...           [trellis: no-useeffect]
  AGENTS.md:8   Never import from \`src/main\` in \`src/renderer\`.           [eslint: no-restricted-imports]
  AGENTS.md:12  Don't edit \`src/generated/\`; it is regenerated ...        [trellis: scope]
  ...
Already enforced (1):
  AGENTS.md:4   Never use \`console.log\` in product code ...              [eslint: no-console]

Config for the enforceable rules (paste into your repo, then run it in CI):
--- eslint.config.js ---
--- trellis.toml ---`;

export const SCAN_OUTPUT = `$ trellis scan examples/agent_pr.diff
agent_pr.diff: 6 finding(s).
  WARN  IMPLEMENTATION_SUMMARY.md  [scope] A new document nobody asked for.
        fix: Delete it and put the explanation in the PR description.
  WARN  package-lock.json  [scope] The lockfile changed but \`package.json\` did not.
  WARN  src/renderer/Settings.tsx:6  [bare-suppression] \`eslint-disable\` has no reason.
  WARN  src/renderer/Settings.tsx:8  [workaround-comment] This comment excuses a workaround.
  ERROR src/renderer/Settings.tsx:9  [no-useeffect] Product code does not call useEffect (AGENTS.md).
        fix: Use the useSyncedState hook from src/hooks, or derive the value during render.
  WARN  src/renderer/Settings.tsx:10  [commented-out-code] 2 line(s) of commented-out code.`;

export const CHECK_OUTPUT = `$ trellis check --base origin/main
Review debt (count before -> after this change):
   ok   warn   workaround-comment: 0 new, 1 paid off  (+0 / -1)
  FAIL  error  no-print: 1 new, 3 left  (+1 / -0)
1 rule(s) failed: no-print`;
