# Pre-registration: does lint catch slop?

Written and committed before any lint pack was run on the study data. Changes after the first run go in
"Deviations" at the end, with the date and the reason. Nothing in the results may be described without its
deviation.

## Question

When an anti-slop lint rule flags a line that a coding agent added in a real pull request, is that line
removed or changed later in the same pull request more often than other added lines in pull requests of the
same size? Is it more often than lines flagged by stock linter configs? And how often does a pack flag a merged
pull request where nothing it flagged was touched again (a false alarm)?

## Why this is open (prior-art scan, December 2026)

Each anti-slop tool publishes its own precision on its own sample (eslint-plugin-ai-guard, slopgate, FixMySlop,
agent-roast, cheatguard). Discipline (orieg.github.io/discipline) measures the precision of its own gates on merged
agent pull requests. Static-analysis studies on AIDev (arXiv 2601.20109, SonarQube; DOI 10.1145/3805760.3814886,
Pylint and Bandit) count issues but use no anti-slop rules and do not check whether flagged lines were fixed. We
found no study that runs several anti-slop packs on the same real agent pull requests against what the pull
request later undid.

## Data

- AIDev on Hugging Face (`hao-li/AIDev`), revision `b8dc67df93e7c11f6f20c84129db7232eb1ec253` (main, last
  modified 2026-10-21): `pull_request`, `pr_commits`, `pr_commit_details`, `pr_review_comments`.
- Sample: the same procedure as `eval_v1/eval_scan.py --sample 12000`: pull requests with 2 or more commits,
  shuffled with `random.Random(0)`, first 12,000. On this revision that gives 12,000 pull requests, 8,213 merged.
  (The earlier `scan_v1.json` run used an older download and has 11,996 and 8,211; its numbers are not reused.)
- Files: every (pull request, commit, file) row whose file ends in `.ts .tsx .mts .cts .js .jsx .mjs .cjs` (JS/TS)
  or `.py` (Python) and whose status is not `removed`. Each file is fetched at that commit from
  `raw.githubusercontent.com` (free, no API quota). Before writing this, only file counts and a 400-file fetch
  test were run (97% found); no lint output and no outcomes were looked at.
- Skipped: files over 1 MB, files with any line over 1,000 characters (minified or generated), and paths Trellis
  skips by default (`paths.is_skipped`, e.g. `node_modules/`, `dist/`, lock files). Fetch failures are counted and
  reported.

## Unit and outcome

- Unit: a distinct non-blank added line text (whitespace-stripped) per file per pull request, as in
  `eval_scan.py`.
- Flagged by a pack: a finding whose start line is a line that the same commit added, in the version of the file at
  that commit. Only the start line of a multi-line finding counts.
- Undone (primary outcome): the pull request removes that text from the file at least as many times as it adds
  it (`undone_line` in `eval_scan.py`). This is a proxy: an undone line was changed by the agent, a reviewer or CI;
  it is not proof the line was slop.
- Review comment (secondary outcome): a human (`user_type == "User"`) inline review comment in
  `pr_review_comments` on the same pull request and path whose commented line (last line of `diff_hunk`, starting
  with `+`) has the same stripped text.

## Packs (all pinned; licences checked; nothing vendored into this repository)

| Id | Pack | Version | Runner | Licence |
|---|---|---|---|---|
| A1 | dmmulroy/anti-slop, 18 generic rules + `oxc/no-accumulating-spread` (Effect rules off) | git `63dbb09` | oxlint 1.78.0 + @oxlint/plugins 1.78.0 | MIT |
| A2 | @cloudflare/oxlint-config | 0.2.0 | oxlint 1.96.0, type-aware rules off | Apache-2.0 |
| A3 | @factory/eslint-plugin, the 12 `@factory/*` rules of `recommended` (without its airbnb, jest and prettier base) | 0.1.0 | ESLint 9.39.5 | MIT (npm) / Apache-2.0 (GitHub) |
| A4 | eslint-plugin-ai-guard `flat/recommended` | 1.4.10 | ESLint 10.16.0 | MIT |
| A5 | slopgate, default confidence (high) | 1.0.4 | its CLI | MIT |
| P1 | SlopCodeBench's Ruff selection (76 codes, `packs/scb_ruff_select.txt`) | git `de70a47` | Ruff 0.17.6 | MIT |
| P2 | slopgate Python rules | 1.0.4 | its CLI | MIT |

Baselines:

| Id | Baseline |
|---|---|
| B0 | PR size: the undone rate of all units in the same language and size bin |
| B1 | Stock ESLint: `@eslint/js` 10.0.1 recommended + typescript-eslint 8.74.0 recommended, ESLint 10.16.0 |
| B2 | Ruff 0.17.6 defaults (`ruff check --isolated`) |
| B3 | Trellis 0.1.1 line checks (`line_rules(Config())`), scored on the same units, re-run on this revision |
| B4 | Claude Haiku (`results/llm_v1.json`, 862 pull requests, older download). Not re-run: no paid API calls. Quoted as context only, on overlapping pull request ids. |

Files are linted one at a time, without the project's dependencies or tsconfig. So type-aware rules and import
resolution do not run. This is the same for every pack.

FixMySlop and agent-roast are not included as packs. FixMySlop is a scanner with an LLM mode, and agent-roast
judges whole commits rather than lines. They are cited only.

## Size bins (fixed now)

Total added lines in the pull request, over all files and commits: 1–50, 51–200, 201–1,000, over 1,000.

## Metrics, per pack and language

- Flags per 100 pull requests in that language (pull requests with at least one fetched file in it).
- Undone rate of flagged units, with a Wilson 95% interval.
- O/E: observed undone flagged units divided by expected, where expected = sum over bins of (flagged units in
  bin x B0 undone rate in bin). 95% interval from 1,000 bootstrap resamples of pull requests (seed 0).
- False alarms per 100 pull requests: merged pull requests with at least one flagged unit and none undone, per
  100 pull requests in that language.
- Review-comment O/E, same construction, using the review-comment outcome.
- Everything also reported per size bin.

## Pass bar (fixed now)

A pack catches slop on this outcome if both hold:

1. O/E is at least 1.5 and the lower end of its 95% interval is above 1.0.
2. At most 3 false alarms per 100 pull requests in that language (the same limit as Trellis's built-in checks).

H1: at least one anti-slop pack (A1–A5, P1, P2) passes.
H2: an anti-slop pack's O/E is higher than the stock baseline for its language (B1 for JS/TS, B2 for Python):
the bootstrap 95% interval of the difference excludes 0.

Per-rule results (rules with at least 30 flagged units) use the same bar but are exploratory. A rule that passes
is a lead for later work, not a headline.

## Kill criteria (fixed now)

- K1: if fewer than 60% of the file versions can be fetched, stop and report. The sample would not be
  representative.
- K2: a pack that produces output for fewer than 90% of its files is reported as "not evaluable". Its config is
  not tuned to make it run.
- K3: if no pack passes the bar, the headline is negative: "on this outcome, the anti-slop packs we tested do not
  flag lines that get undone more often than size alone predicts". No rules are picked after the fact to make a
  positive headline.
- K4: if linting all files would take more than 24 hours of CPU time, run a seeded half of the pull requests
  (`random.Random(1)`), decided now, and say so.
- No pack configuration changes after the first look at outcomes. Bugs in our scoring code may be fixed; each
  fix is logged below.

## Compute

CPU only. No GPU and no paid API calls. File fetches use public raw URLs.

## Deviations

All logged before any outcome was computed.

1. 2026-12-06, harness fix. A dry run of `lint.py` on 60 pull requests (no scoring) showed that ESLint and
   oxlint report "unused eslint-disable directive" messages without a rule id. `lint.py` first counted these as
   parse errors. They are now ignored: they are neither parse errors nor findings of a pack rule.
2. 2026-12-06, Haiku (B4). `results/llm_v1.json` stores only aggregate numbers, not per-pull-request ids, so the
   overlap comparison is not possible. B4 is quoted as aggregate context only.
3. 2026-12-06, P1. Ruff 0.17.6 ignores the `DOC` selector without `--preview`, so P1 runs 75 of its 76 codes.
4. 2026-12-06, K4 triggered for slopgate (A5, P2) only. The other packs finished all 170,826 fetched files in
   about 25 minutes. slopgate runs once per commit directory (26,236 of them) and took about 8 seconds each on 8
   cores, about 60 CPU hours in total. As K4 says, slopgate runs on the seeded half of the pull requests
   (`random.Random(1)` over the sorted ids of pull requests with a fetched file; `--subset-seed 1` in `lint.py`
   and `score.py`). Its numbers, and the baselines it is compared with, are scored on that half only. Before
   this, 13 slopgate runs printed no JSON. `lint.py` now records stderr for such runs, and their files count as
   not evaluated.
5. 2026-12-11, harness fix found after the results were seen (during the claim audit for the paper). ESLint
   reports "Definition for rule '<plugin>/<rule>' was not found" when a file has a disable comment naming a plugin
   the pack does not load. These messages carry a rule id, so `lint.py` counted them as findings of A3, A4 and B1
   (for example `react-hooks/exhaustive-deps` under ai-guard). They are not findings of any rule the pack runs.
   `lint.py` now drops them; A3, A4 and B1 were re-linted and all results re-scored. The outcome, metrics and pass
   bar are unchanged. Old and new numbers are reported in `RESULTS.md`.
6. 2026-12-11, analyses added after an internal review of the paper draft, after the results were seen. None
   changes the outcome, metrics, pass bar or any pre-registered number. (a) Paired bootstrap differences from the
   stock linter on S1, review and S2 (Amendment 1 promised a stock comparison without fixing its form). (b)
   Bonferroni-adjusted intervals for the comparisons with stock. (c) False alarms per 100 merged PRs, next to the
   pre-registered per-100-PRs rate. (d) Four exploratory robustness runs of `score.py`, collected in
   `results/lint_slop_v1_robustness.json` by `robustness.py`: `--net` (per-commit net counts from
   `prepare_net.py`, so that a line moved within one commit no longer counts as undone), `--fine-bins` (the >1000
   bin split at 5,000 and 20,000), `--cluster-repo` (bootstrap over repositories) and `--drop-rule B1:no-undef`.
   (e) The exploratory own-rule subset of A1 no longer includes the stock Oxlint rule `no-accumulating-spread`,
   which the pack enables but did not write. (f) `score.py --subset-seed` now also restricts the parsed-file
   counts to the half; before, they counted all PRs. (g) slopgate's unevaluated-file counts, previously only in
   the run log's summary line, are copied by hand into `results/lint_slop_v1_sg_coverage.json`; placed next to the
   lint output as `SG_coverage.json`, `score.py` copies them into the results.
7. 2026-12-27, clarification and replication fixes from a code review, after the results were seen. No result was
   re-run or changed. (a) "Files" above says every row whose status is not `removed`; `prepare.py` keeps only rows
   that add at least one non-blank line, because a deletion-only change has no added line to score. The 175,013 file
   versions and the fetched share count those rows only. (b) `prepare.py` creates its output directory. (c) `lint.py`
   now writes `SG_coverage.json` itself. (d) `fetch_head.py` keeps the first fetch date when rerun on an existing
   snapshot. (e) `score.py --subset-seed` now restricts the top-level `prs`, `merged` and `fetch` counts to the half.
   The committed `lint_slop_v1_half.json` predates this: those three fields, `fetched_share` and `K1_stop` there
   describe the full sample. No table or paper number reads them; its `file_versions` and per-language results are
   for the half.

## Amendment 1: sensitivity outcomes (2026-12-06)

Added after the primary results for every pack except slopgate had been seen, at the PI's request. The
outcomes below were specified, and this amendment committed, before their data was fetched or scored. They do
not change the primary verdict. If a pack passes on one of them, that is reported as a sensitivity finding
only.

- S1, removed after merge. Merged pull requests only. A flagged line that the pull request did not undo is
  "removed after merge" if its file still exists on the repository's default branch (fetched from
  `raw.githubusercontent.com/<repo>/HEAD/<path>` on the date in `meta.json`) and no line in that file has the
  same stripped text. Lines whose file is gone or renamed are left out. Script: `fetch_head.py`.
- S2, looser review-comment join. The same as the review-comment outcome, but a comment counts for every added
  line among the last four lines of its `diff_hunk`, not only the commented line.
- For both: O/E against all added lines with the same outcome, by size bin, with the same bootstrap. "Passes"
  means O/E at least 1.5 with the lower end of the 95% interval above 1.0. False alarms are not defined for these
  outcomes. The comparison with stock ESLint recommended (B1) and Ruff defaults (B2) is reported for each.

