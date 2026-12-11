"""Write the study sample (the same 12,000 pull requests as prepare.py) and the seeded half used for slopgate.

Usage: python sample_ids.py <AIDev dir> <files dir> <out.csv> [--sample 12000] [--seed 0] [--subset-seed 1]
"""

import argparse
import collections
import csv
import json
import random
from pathlib import Path

import pyarrow.parquet as pq

ap = argparse.ArgumentParser()
ap.add_argument("data")
ap.add_argument("files")
ap.add_argument("out")
ap.add_argument("--sample", type=int, default=12000)
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--subset-seed", type=int, default=1)
a = ap.parse_args()
D = Path(a.data)
commits = collections.Counter(pq.read_table(D / "pr_commits.parquet", columns=["pr_id"]).column("pr_id").to_pylist())
pool = sorted(str(p) for p, n in commits.items() if n >= 2)
random.Random(a.seed).shuffle(pool)
need = set(pool[: a.sample])
pr = {
    str(r["id"]): r
    for r in pq.read_table(D / "pull_request.parquet", columns=["id", "number", "repo_url", "agent"]).to_pylist()
    if str(r["id"]) in need
}
status = json.loads((Path(a.files) / "status.json").read_text())
half = sorted({k.split("|", 1)[0] for k, s in status.items() if s == "ok"})  # as in lint.py / score.py --subset-seed
random.Random(a.subset_seed).shuffle(half)
half = set(half[: len(half) // 2])
with open(a.out, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["pr_id", "repo", "number", "agent", "in_slopgate_half"])
    for p in sorted(pr, key=int):
        r = pr[p]
        w.writerow(
            [p, r["repo_url"].replace("https://api.github.com/repos/", ""), r["number"], r["agent"], int(p in half)]
        )
print(len(pr), len(half))
