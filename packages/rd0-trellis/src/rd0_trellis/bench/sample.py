"""Build a bench sample from a local AIDev download (https://huggingface.co/datasets/hao-li/AIDev).

A sample is a gzipped JSON file with, for each sampled PR: repository, merged flag and size (added lines); for each
(PR, file) how often each line text was added and removed across the PR's commits; for each JS/TS or Python file
version the non-blank added lines by line number; Trellis line-check flags; and inline human review comments
joined to added lines.
"""

from __future__ import annotations

import collections
import gzip
import json
import random
import re
from pathlib import Path

from .. import paths as P
from ..config import Config
from ..diff import from_github_files
from ..rules import line_rules
from . import lang, line_hash

FORMAT = 1


def build(aidev: str, out: str, n: int = 12000, seed: int = 0, log=print) -> dict:
    try:
        import pyarrow.parquet as pq
    except ImportError as e:  # pragma: no cover
        raise SystemExit("trellis bench sample needs pyarrow: pip install 'rd0-trellis[bench]'") from e
    D = Path(aidev)
    cfg = Config()
    rules = line_rules(cfg)
    commits = collections.Counter(
        pq.read_table(D / "pr_commits.parquet", columns=["pr_id"]).column("pr_id").to_pylist()
    )
    pool = sorted(str(p) for p, k in commits.items() if k >= 2)  # one-commit PRs cannot undo their own lines
    random.Random(seed).shuffle(pool)
    need = set(pool[:n])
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
    added = collections.defaultdict(collections.Counter)
    removed = collections.defaultdict(collections.Counter)
    versions = {}
    trellis = set()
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
            if not lang(r["filename"]):
                continue
            fds = from_github_files([r])
            if not fds:
                continue
            f = fds[0]
            key = f"{pid}|{f.path}"
            for _, ln in f.added:
                if ln.strip():
                    added[key][line_hash(ln)] += 1
            for _, ln in f.removed:
                if ln.strip():
                    removed[key][line_hash(ln)] += 1
            if f.status in ("deleted", "removed") or P.is_skipped(f.path, cfg.ignore):
                continue
            lines = {no: line_hash(ln) for no, ln in f.added if ln.strip()}
            if lines:
                versions[f"{pid}|{r['sha']}|{f.path}"] = lines
            text = dict(f.added)
            for rule in rules:
                if rule.applies(f.path):
                    for no, *_ in rule.hits(f.path, f.added):
                        if text.get(no, "").strip():
                            trellis.add((pid, f.path, rule.id, line_hash(text[no])))
        if g % 10 == 0:
            log(f"row group {g}/{pf.num_row_groups}: {len(versions):,} file versions")
    by_url = {(m["repo"], m["number"]): pid for pid, m in pr.items() if pid in need}
    commented, commented_loose = set(), set()
    t = pq.read_table(D / "pr_review_comments.parquet", columns=["user_type", "diff_hunk", "path", "pull_request_url"])
    for r in t.to_pylist():
        if r["user_type"] != "User" or not r["diff_hunk"] or not r["pull_request_url"]:
            continue
        m = re.match(r"https://api\.github\.com/repos/(.+)/pulls/(\d+)$", r["pull_request_url"])
        pid = m and by_url.get((m.group(1), int(m.group(2))))
        if not pid:
            continue
        hunk = r["diff_hunk"].rstrip("\n").split("\n")
        if hunk[-1].startswith("+") and hunk[-1][1:].strip():  # GitHub anchors the comment on the hunk's last line
            commented.add((pid, r["path"], line_hash(hunk[-1][1:])))
        for x in hunk[-4:]:
            if x.startswith("+") and x[1:].strip():
                commented_loose.add((pid, r["path"], line_hash(x[1:])))
    s = {
        "format": FORMAT,
        "source": {"aidev": str(D), "n": n, "seed": seed},
        "pr": {p: pr[p] for p in sorted(need)},
        "added": {k: dict(v) for k, v in added.items()},
        "removed": {k: dict(v) for k, v in removed.items()},
        "versions": versions,
        "trellis": sorted(trellis),
        "commented": sorted(commented),
        "commented_loose": sorted(commented_loose),
    }
    save(s, out)
    return s


def save(s: dict, out: str) -> None:
    with gzip.open(out, "wt", encoding="utf-8") as fh:
        json.dump(s, fh)


def load(path: str) -> dict:
    """Load a sample; JSON object keys come back as strings, so line numbers and hashes are turned back into ints."""
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        s = json.load(fh)
    if s.get("format") != FORMAT:
        raise SystemExit(f"trellis bench: {path} is not a format-{FORMAT} bench sample")
    s["added"] = {tuple(k.split("|", 1)): {int(h): c for h, c in v.items()} for k, v in s["added"].items()}
    s["removed"] = {tuple(k.split("|", 1)): {int(h): c for h, c in v.items()} for k, v in s["removed"].items()}
    s["versions"] = {tuple(k.split("|", 2)): {int(n): h for n, h in v.items()} for k, v in s["versions"].items()}
    s["trellis"] = {tuple(x) for x in s["trellis"]}
    s["commented"] = {tuple(x) for x in s["commented"]}
    s["commented_loose"] = {tuple(x) for x in s["commented_loose"]}
    return s
