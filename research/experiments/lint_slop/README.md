# Does lint catch slop?

Pre-registered study (`PREREG.md`, committed before any pack ran on the data). Results: `RESULTS.md`; tables
generated from the result files: `TABLES.md`.

```bash
bash research/experiments/lint_slop/setup.sh               # pinned packs into ~/lintslop (Node.js 24, Ruff)
python research/experiments/lint_slop/prepare.py ~/aidev ~/lintslop/run/prepared.pkl   # about 5 minutes, 4 GB RAM
python research/experiments/lint_slop/fetch.py ~/lintslop/run/prepared.pkl ~/lintslop/run/files   # 175k raw fetches
python research/experiments/lint_slop/lint.py ~/lintslop/run/files ~/lintslop/run/lint --packs A1,A2,A3,A4,B1,P1,B2
python research/experiments/lint_slop/lint.py ~/lintslop/run/files ~/lintslop/run/lint --packs SG --subset-seed 1
python research/experiments/lint_slop/fetch_head.py ~/lintslop/run/prepared.pkl ~/lintslop/run/files ~/lintslop/run/head   # S1: default-branch files, merged PRs
python research/experiments/lint_slop/score.py ~/lintslop/run/prepared.pkl ~/lintslop/run/files ~/lintslop/run/lint \
  research/results/lint_slop_v1.json --skip SG --head ~/lintslop/run/head
python research/experiments/lint_slop/score.py ~/lintslop/run/prepared.pkl ~/lintslop/run/files ~/lintslop/run/lint \
  research/results/lint_slop_v1_half.json --subset-seed 1 --head ~/lintslop/run/head
python research/experiments/lint_slop/sample_ids.py ~/aidev ~/lintslop/run/files research/experiments/lint_slop/sample_ids.csv
# Exploratory robustness runs (deviation 6), each with --skip SG on the full sample:
mkdir -p ~/lintslop/robust
python research/experiments/lint_slop/prepare_net.py ~/aidev ~/lintslop/run/net.pkl
for x in "net --net $HOME/lintslop/run/net.pkl" "fine --fine-bins" "cluster --cluster-repo" "noundef --drop-rule B1:no-undef"; do
  set -- $x; n=$1; shift
  python research/experiments/lint_slop/score.py ~/lintslop/run/prepared.pkl ~/lintslop/run/files ~/lintslop/run/lint \
    ~/lintslop/robust/$n.json --skip SG "$@"
done
python research/experiments/lint_slop/robustness.py ~/lintslop/robust research/results/lint_slop_v1_robustness.json
python research/experiments/lint_slop/report.py research/results/lint_slop_v1.json \
  research/results/lint_slop_v1_half.json research/experiments/lint_slop/TABLES.md
python research/experiments/lint_slop/figs.py research/results/lint_slop_v1.json research/experiments/lint_slop/figures
```

`~/aidev` holds `pull_request`, `pr_commits`, `pr_commit_details` and `pr_review_comments` from `hao-li/AIDev` at
revision `b8dc67df93e7c11f6f20c84129db7232eb1ec253`. CPU only; no paid API calls. The seven non-slopgate packs take
about 25 minutes on 8 cores. slopgate takes about 4 hours on half the PRs.
