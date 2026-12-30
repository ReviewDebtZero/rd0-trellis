"""Check that `trellis bench score` reproduces the study's scores from the same lint output.

Usage: python bench_repro.py <bench full.json> <bench half.json> <out.json>
(full/half: `trellis bench score ... --out`, on the study's lint files; commands in README.md.)
"""

import json
import sys
from pathlib import Path

RES = Path(__file__).resolve().parents[2] / "results"
KEYS = [
    "flagged_units",
    "flagged_prs",
    "undone",
    "oe",
    "false_alarms_per_100_prs",
    "commented_n",
    "review_oe",
    "passes",
]


def compare(old, new):
    n, bad = 0, []
    for lg, L in old["languages"].items():
        for k in ("prs", "units", "base_undone"):
            n += 1
            if L[k] != new["languages"][lg][k]:
                bad.append([lg, k])
        for p, m in L["packs"].items():
            q = new["languages"][lg]["packs"].get(p)
            for k in KEYS:
                if k in m and q is not None:
                    n += 1
                    if m[k] != q.get(k):
                        bad.append([lg, p, k, m[k], q.get(k)])
    return n, bad


out = {}
for name, path, ref in [("full", sys.argv[1], "lint_slop_v1.json"), ("half", sys.argv[2], "lint_slop_v1_half.json")]:
    n, bad = compare(json.loads((RES / ref).read_text()), json.loads(Path(path).read_text()))
    out[name] = {"reference": ref, "values_compared": n, "mismatches": bad}
    print(f"{name}: {n} values compared, {len(bad)} mismatches")
Path(sys.argv[3]).write_text(json.dumps(out, indent=1) + "\n")
