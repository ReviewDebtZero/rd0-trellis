#!/usr/bin/env bash
# The paper's demo: Trellis Bench on the first 200 PRs of the 12,000-PR sample, stock ESLint vs anti-slop (A1).
# Needs ~/aidev (see README.md) and the pinned packs from setup.sh. Writes timings to research/results/bench_demo.json.
set -euo pipefail
export PATH="$HOME/.nvm/versions/node/v24.22.2/bin:$PATH"   # Node 24, as in setup.sh
L=~/lintslop; D=${1:-~/bench/demo}; mkdir -p "$D"; OUT=$(cd "$(dirname "$0")/../../results" && pwd)/bench_demo.json
t() { local s; s=$(date +%s); "$@"; echo $(( $(date +%s) - s )); }
ts=$(t trellis bench sample ~/aidev "$D/s.json.gz" --sample 200 | tail -1)
tf=$(t trellis bench fetch "$D/s.json.gz" "$D/files" | tail -1)
tb=$(t trellis bench lint "$D/files" "$D/stock.jsonl" --lang js --format eslint \
  --cmd "$L/tools/node_modules/.bin/eslint -c $L/tools/eslint.rec.mjs -f json --no-warn-ignored" | tail -1)
ta=$(t trellis bench lint "$D/files" "$D/antislop.jsonl" --lang js --format oxlint \
  --cmd "$L/as/node_modules/.bin/oxlint -c $L/as/oxlint.config.ts -f json" | tail -1)
tr=$(t trellis bench score "$D/s.json.gz" "$D/files" --stock js=stock --out "$D/score.json" \
  --pack "stock=js:$D/stock.jsonl:Stock ESLint recommended" --pack "antislop=js:$D/antislop.jsonl:anti-slop" | tail -1)
python3 - "$D/score.json" "$OUT" "$ts" "$tf" "$tb" "$ta" "$tr" <<'P'
import json, os, sys
r = json.load(open(sys.argv[1]))
s = dict(zip(["sample", "fetch", "lint_stock", "lint_antislop", "score"], map(int, sys.argv[3:])))
json.dump({"seconds": s, "cpus": os.cpu_count(), "score": r}, open(sys.argv[2], "w"), indent=1)
P
echo "wrote $OUT"
