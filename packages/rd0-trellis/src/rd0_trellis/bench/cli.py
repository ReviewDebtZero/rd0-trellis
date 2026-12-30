"""`trellis bench ...` subcommands."""

from __future__ import annotations

import json
import sys


def _log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def cmd_sample(a) -> int:
    from .sample import build

    s = build(a.aidev, a.out, n=a.sample, seed=a.seed, log=_log)
    print(json.dumps({"prs": len(s["pr"]), "file_versions": len(s["versions"]), "out": a.out}))
    return 0


def cmd_fetch(a) -> int:
    from .fetch import fetch
    from .sample import load

    print(json.dumps(fetch(load(a.sample), a.files, threads=a.threads, log=_log)))
    return 0


def cmd_lint(a) -> int:
    from .lint import run

    summary = run(
        a.files, a.out, a.cmd, a.format, a.lang, jobs=a.jobs, chunk=a.chunk, subset_seed=a.subset_seed, log=_log
    )
    print(json.dumps(summary))
    return 1 if summary["files"] and summary["not_ok"] == summary["files"] else 0


def _pack(spec: str):
    """NAME=LANG:PATH[:LABEL] -> (name, language, path, label)."""
    try:
        name, rest = spec.split("=", 1)
        lg, rest = rest.split(":", 1)
    except ValueError:
        raise SystemExit(f"trellis bench: --pack {spec!r}: expected NAME=LANG:PATH[:LABEL]") from None
    if len(rest) >= 2 and rest[0].isalpha() and rest[1] == ":":
        p_tail, _, label = rest[2:].partition(":")
        path = rest[:2] + p_tail
    else:
        path, _, label = rest.partition(":")
    if lg not in ("js", "py"):
        raise SystemExit(f"trellis bench: --pack {spec!r}: language must be js or py")
    return name, lg, path, label or name


def cmd_score(a) -> int:
    from .sample import load
    from .score import score, table

    stock = dict(x.split("=", 1) for x in a.stock)
    res = score(
        load(a.sample),
        a.files,
        [_pack(p) for p in a.pack],
        stock=stock,
        subset_seed=a.subset_seed,
        trellis=not a.no_trellis,
        boots=a.boots,
        bar={"oe": a.bar_oe, "ci_low": a.bar_ci_low, "false_alarms": a.bar_false_alarms},
    )
    if a.out:
        with open(a.out, "w") as fh:
            json.dump(res, fh, indent=1)
    sys.stdout.write(json.dumps(res, indent=1) + "\n" if a.json else table(res))
    return 0


def add_parser(sub) -> None:
    b = sub.add_parser(
        "bench",
        help="score lint packs on real agent PRs (AIDev): are flagged lines undone more often than PR size predicts?",
    )
    bs = b.add_subparsers(dest="bench_cmd", required=True)

    s = bs.add_parser("sample", help="build a sample from a local AIDev download (needs pyarrow)")
    s.add_argument(
        "aidev",
        help="directory with AIDev's pull_request, pr_commits, pr_commit_details and pr_review_comments parquet files",
    )
    s.add_argument("out", help="sample file to write (.json.gz)")
    s.add_argument("--sample", type=int, default=12000, help="PRs with at least two commits (default 12000)")
    s.add_argument("--seed", type=int, default=0, help="shuffle seed; a smaller --sample is a subset of a larger one")
    s.set_defaults(fn=cmd_sample)

    f = bs.add_parser("fetch", help="download each sampled file version from raw.githubusercontent.com")
    f.add_argument("sample")
    f.add_argument("files", help="directory for the fetched files and status.json")
    f.add_argument("--threads", type=int, default=32)
    f.set_defaults(fn=cmd_fetch)

    li = bs.add_parser("lint", help="run one lint command on the fetched files; writes JSONL findings")
    li.add_argument("files")
    li.add_argument("out", help="JSONL file to write")
    li.add_argument(
        "--cmd",
        required=True,
        help="linter command with JSON output; relative file paths are appended, "
        "e.g. 'npx eslint -c /abs/eslint.config.mjs -f json "
        "--no-warn-ignored'",
    )
    li.add_argument("--format", required=True, choices=["eslint", "oxlint", "ruff", "slopgate"])
    li.add_argument("--lang", required=True, choices=["js", "py", "both"])
    li.add_argument("--jobs", type=int, default=8)
    li.add_argument("--chunk", type=int, default=300, help="files per linter run")
    li.add_argument("--subset-seed", type=int, help="lint only a seeded half of the PRs, for slow packs")
    li.set_defaults(fn=cmd_lint)

    sc = bs.add_parser("score", help="O/E, intervals, false alarms and the gap to a stock linter")
    sc.add_argument("sample")
    sc.add_argument("files")
    sc.add_argument(
        "--pack",
        action="append",
        default=[],
        metavar="NAME=LANG:PATH[:LABEL]",
        help="a JSONL file from `bench lint`; repeat for each pack",
    )
    sc.add_argument(
        "--stock",
        action="append",
        default=[],
        metavar="LANG=NAME",
        help="pack every other pack in LANG is compared with, e.g. js=eslint-recommended",
    )
    sc.add_argument("--subset-seed", type=int, help="score only the seeded half used by `bench lint --subset-seed`")
    sc.add_argument("--no-trellis", action="store_true", help="leave out Trellis's own line checks")
    sc.add_argument("--boots", type=int, default=1000)
    sc.add_argument("--bar-oe", type=float, default=1.5, help="pass bar: O/E at least this (default 1.5)")
    sc.add_argument("--bar-ci-low", type=float, default=1.0, help="pass bar: interval lower end above this")
    sc.add_argument("--bar-false-alarms", type=float, default=3.0, help="pass bar: false alarms /100 PRs at most")
    sc.add_argument("--out", help="also write the full results as JSON")
    sc.add_argument("--json", action="store_true", help="print JSON instead of a Markdown table")
    sc.set_defaults(fn=cmd_score)
