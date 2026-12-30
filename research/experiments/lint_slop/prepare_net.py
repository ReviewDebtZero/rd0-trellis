"""Exploratory (added after review): per-commit net added and removed line counts, for the stricter "undone" check.

A line removed and re-added in the same commit (re-indented, moved, or a rewritten hunk that keeps it) counts as
both added and removed in prepare.py. Here each commit's counts are netted first, so such lines cancel out: a line
is "net-undone" when the PR's net removals of its text, over commits where removals exceed additions, are at least
its net additions. AIDev has no commit timestamps, so this does not check that the removal came later.

Usage: python prepare_net.py <AIDev dir> <out.pkl> [--sample 12000] [--seed 0]
"""

import argparse
import collections
import hashlib
import pickle
import random
from pathlib import Path

import pyarrow.parquet as pq
from rd0_trellis.diff import from_github_files

JS = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs")


def lang(path):
    return "js" if path.endswith(JS) else "py" if path.endswith(".py") else None


def h(text):
    return int.from_bytes(hashlib.blake2b(text.strip().encode(), digest_size=8).digest(), "big")


ap = argparse.ArgumentParser()
ap.add_argument("data")
ap.add_argument("out")
ap.add_argument("--sample", type=int, default=12000)
ap.add_argument("--seed", type=int, default=0)
a = ap.parse_args()
D = Path(a.data)
commits = collections.Counter(pq.read_table(D / "pr_commits.parquet", columns=["pr_id"]).column("pr_id").to_pylist())
pool = sorted(str(p) for p, n in commits.items() if n >= 2)
random.Random(a.seed).shuffle(pool)
need = set(pool[: a.sample])
pos = collections.defaultdict(collections.Counter)  # (pid, path) -> line hash -> net additions over commits
neg = collections.defaultdict(collections.Counter)
pf = pq.ParquetFile(D / "pr_commit_details.parquet")
for g in range(pf.num_row_groups):
    for r in pf.read_row_group(g, columns=["pr_id", "sha", "filename", "status", "patch"]).to_pylist():
        pid = str(r["pr_id"])
        if pid not in need or not r.get("filename") or not lang(r["filename"]):
            continue
        fds = from_github_files([r])
        if not fds:
            continue
        f = fds[0]
        c = collections.Counter(h(ln) for _, ln in f.added if ln.strip())
        c.subtract(h(ln) for _, ln in f.removed if ln.strip())
        for k, v in c.items():
            if v > 0:
                pos[(pid, f.path)][k] += v
            elif v < 0:
                neg[(pid, f.path)][k] -= v
    if g % 10 == 0:
        print(g, pf.num_row_groups, len(pos), flush=True)
with open(a.out, "wb") as fh:
    pickle.dump({"pos": dict(pos), "neg": dict(neg)}, fh)
