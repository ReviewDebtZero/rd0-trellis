# Negative-result paper plan: "Does lint catch slop?"

Target: ICPC 2027 RENE (Replications and Negative Results); see main.tex. The ICSME NIER plan below is superseded.
conf.researchr.org on 2026-12-06: IEEE two-column `\documentclass[conference]{IEEEtran}`, at most 5 pages of text
and figures plus 1 page of references, double-anonymous, EasyChair. NIER dates: to be announced. The research
track's dates (abstract 19 Feb 2027, paper 26 Feb 2027) are used as the working deadline. Recheck the NIER page
when its dates are posted.

## Claim (one sentence)

On 12,000 real agent PRs, lines flagged by popular anti-slop lint packs are barely more likely to be undone than
any added line in a PR of the same size, no pack beats stock ESLint recommended, and every pack, stock or
anti-slop, raises false alarms on 15 to 28 of every 100 PRs.

## Sections (about 4 pages)

1. Introduction (0.6 p): rule 21 of the No AI Slop Manifesto, "fight slop with lint rules"; packs publish
   self-measured precision on their own samples; nobody compared them on the same real PRs. Contributions.
2. Study design (1 p): pre-registration; AIDev sample; file versions; unit, undone, O/E with size bins; packs
   and baselines table (versions, licences); pass bar; deviations.
3. Results (1.3 p): Table 1 (O/E and false alarms, both languages); Figure 1 (O/E with CIs and false alarms);
   stock ESLint comparison (central); size bins; ai-guard below chance; exploratory rules; sensitivity S1 (removed
   after merge) and S2 (looser review join), Table 2.
4. Discussion (0.5 p): what "no" means and does not mean; dense flags; lint in the loop vs after the fact; what a
   pack author should measure.
5. Threats (0.3 p), related work (0.3 p), conclusion.
6. AI-use disclosure, as IEEE requires.

## Figures and tables

- Table 1: per pack O/E [95% CI], false alarms /100 PRs (generated/tab_main.tex).
- Table 2: sensitivity S1 and S2 O/E [95% CI] (generated/tab_sens.tex).
- Figure 1: research/experiments/lint_slop/figures/lint_slop_oe (O/E and false alarms per pack).
- Optional Figure 2: undone share by PR-size bin.

## Rules

Every number comes from research/results/lint_slop_v1*.json through make_numbers.py; no number is typed by hand.
Every citation was checked on 2026-12-06 (DOIs on Crossref, arXiv IDs on the arXiv API, URLs fetched).
