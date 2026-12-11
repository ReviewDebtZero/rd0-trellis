"""Collect the exploratory robustness runs of score.py (added after peer review) into one small file.

Usage: python robustness.py <dir with net.json, fine.json, cluster.json, noundef.json> <out.json>
Each input is score.py's output on the full sample with --skip SG and one of --net, --fine-bins, --cluster-repo,
--drop-rule B1:no-undef. The defaults of score.py remain the pre-registered analysis.
"""

import json
import sys
from pathlib import Path

RUNS = {
    "net": "--net net.pkl (prepare_net.py): per-commit net counts; same-commit re-adds cancel",
    "fine": "--fine-bins: >1000 split into 1001-5000, 5001-20000, >20000",
    "cluster": "--cluster-repo: bootstrap resamples repositories",
    "noundef": "--drop-rule B1:no-undef",
}
src, out = Path(sys.argv[1]), Path(sys.argv[2])
res = {"note": "Exploratory; not part of the pre-registered analysis.", "runs": {}}
for name, desc in RUNS.items():
    d = json.loads((src / f"{name}.json").read_text())
    res["runs"][name] = {
        "how": desc,
        "languages": {
            lg: {
                "base_undone": L["base_undone"],
                "packs": {
                    k: {
                        x: m.get(x)
                        for x in (
                            "flagged_units",
                            "oe",
                            "oe_ci",
                            "false_alarms_per_100_prs",
                            "false_alarms_per_100_merged_prs",
                            "passes",
                            "oe_minus_stock_ci",
                            "oe_minus_stock_ci_bonferroni",
                            "beats_stock",
                        )
                    }
                    for k, m in L["packs"].items()
                },
            }
            for lg, L in d["languages"].items()
        },
    }
out.write_text(json.dumps(res, indent=1) + "\n")
print(out)
