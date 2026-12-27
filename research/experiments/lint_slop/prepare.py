"""Build the study sample from AIDev: added and removed line counts, the added lines of every JS/TS and Python
file version, PR sizes, human inline review comments, and Trellis line-check flags (baseline B3).

Usage: python prepare.py <AIDev dir> <out.pkl> [--sample 12000] [--seed 0]
"""

import argparse
import collections
import hashlib
import pickle
import random
import re
from pathlib import Path

import pyarrow.parquet as pq
from rd0_trellis import paths as P
from rd0_trellis.config import Config
from rd0_trellis.diff import from_github_files
from rd0_trellis.rules import line_rules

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
cfg = Config()
RULES = line_rules(cfg)

commits = collections.Counter(pq.read_table(D / "pr_commits.parquet", columns=["pr_id"]).column("pr_id").to_pylist())
pool = sorted(str(p) for p, n in commits.items() if n >= 2)
random.Random(a.seed).shuffle(pool)
need = set(pool[: a.sample])
pr = {}
for r in pq.read_table(
    D / "pull_request.parquet", columns=["id", "number", "merged_at", "repo_url", "agent"]
).to_pylist():
    if str(r["id"]) in need:
        pr[str(r["id"])] = {
            "merged": bool(r["merged_at"]),
            "repo": r["repo_url"].replace("https://api.github.com/repos/", ""),
            "number": r["number"],
            "agent": r["agent"],
            "size": 0,
        }
need &= set(pr)

added = collections.defaultdict(collections.Counter)  # (pid, path) -> line hash -> times added
removed = collections.defaultdict(collections.Counter)
versions = {}  # (pid, sha, path) -> {line number: line hash} for non-blank added lines
trellis = set()  # (pid, path, rule, line hash)
pf = pq.ParquetFile(D / "pr_commit_details.parquet")
cols = [
    c
    for c in ("pr_id", "sha", "filename", "status", "patch", "previous_filename", "additions")
    if c in pf.schema_arrow.names
]
for g in range(pf.num_row_groups):
    for r in pf.read_row_group(g, columns=cols).to_pylist():
        pid = str(r["pr_id"])
        if pid not in need or not r.get("filename"):
            continue
        pr[pid]["size"] += r.get("additions") or 0
        lg = lang(r["filename"])
        if not lg:
            continue
        fds = from_github_files([r])
        if not fds:
            continue
        f = fds[0]
        key = (pid, f.path)
        for _, ln in f.added:
            if ln.strip():
                added[key][h(ln)] += 1
        for _, ln in f.removed:
            if ln.strip():
                removed[key][h(ln)] += 1
        if f.status in ("deleted", "removed") or P.is_skipped(f.path, cfg.ignore):
            continue
        lines = {no: h(ln) for no, ln in f.added if ln.strip()}
        if lines:
            versions[(pid, r["sha"], f.path)] = lines
        text = dict(f.added)
        for rule in RULES:
            if rule.applies(f.path):
                for no, *_ in rule.hits(f.path, f.added):
                    if text.get(no, "").strip():
                        trellis.add((pid, f.path, rule.id, h(text[no])))
    if g % 10 == 0:
        print(g, pf.num_row_groups, len(versions), flush=True)

by_url = {(m["repo"], m["number"]): pid for pid, m in pr.items()}
commented = set()  # (pid, path, line hash)
commented_loose = set()
t = pq.read_table(D / "pr_review_comments.parquet", columns=["user_type", "diff_hunk", "path", "pull_request_url"])
for r in t.to_pylist():
    if r["user_type"] != "User" or not r["diff_hunk"] or not r["pull_request_url"]:
        continue
    m = re.match(r"https://api\.github\.com/repos/(.+)/pulls/(\d+)$", r["pull_request_url"])
    pid = m and by_url.get((m.group(1), int(m.group(2))))
    last = r["diff_hunk"].rstrip("\n").split("\n")[-1]
    if pid and last.startswith("+") and last[1:].strip():
        commented.add((pid, r["path"], h(last[1:])))
    if pid:  # sensitivity S2: any added line among the last four lines of the hunk
        for x in r["diff_hunk"].rstrip("\n").split("\n")[-4:]:
            if x.startswith("+") and x[1:].strip():
                commented_loose.add((pid, r["path"], h(x[1:])))

Path(a.out).parent.mkdir(parents=True, exist_ok=True)
with open(a.out, "wb") as fh:
    pickle.dump(
        {
            "pr": {p: pr[p] for p in need},
            "added": dict(added),
            "removed": dict(removed),
            "versions": versions,
            "trellis": trellis,
            "commented": commented,
            "commented_loose": commented_loose,
        },
        fh,
    )
print("prs", len(need), "versions", len(versions), "trellis flags", len(trellis), "commented", len(commented))
