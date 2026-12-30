"""Run every pinned pack on the fetched file versions and write one JSONL file per pack.

Usage: python lint.py <files dir> <out dir> [--packs A1,A2,...] [--jobs 8]
Each line: {"file": "<pid>/<sha>/<path>", "ok": bool, "findings": [[line, rule], ...]}.
"ok" is false when the tool reports a parse error for the file. Files a tool does not mention are ok with no findings.
Needs setup.sh to have run ($LINTSLOP, default ~/lintslop) and Node.js 24 on PATH.
"""

import argparse
import collections
import concurrent.futures as cf
import json
import os
import random
import subprocess
from pathlib import Path

L = Path(os.environ.get("LINTSLOP", Path.home() / "lintslop"))
HERE = Path(__file__).parent
JS = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs")
SCB = ",".join(
    x.strip()
    for x in (HERE / "packs/scb_ruff_select.txt").read_text().splitlines()
    if x.strip() and not x.startswith("#")
)


def oxlint(d):
    return [str(L / d / "node_modules/.bin/oxlint"), "-c", str(L / d / "oxlint.config.ts"), "-f", "json"]


def eslint(d, cfg):
    return [str(L / d / "node_modules/.bin/eslint"), "-c", str(L / d / cfg), "-f", "json", "--no-warn-ignored"]


RUFF = ["ruff", "check", "--isolated", "--no-cache", "--output-format", "json", "--exit-zero"]
PACKS = {
    "A1": ("js", "oxlint", oxlint("as")),
    "A2": ("js", "oxlint", oxlint("cf")),
    "A3": ("js", "eslint", eslint("fac", "eslint.factory.mjs")),
    "A4": ("js", "eslint", eslint("tools", "eslint.aiguard.mjs")),
    "B1": ("js", "eslint", eslint("tools", "eslint.rec.mjs")),
    "P1": ("py", "ruff", RUFF + ["--select", SCB]),
    "B2": ("py", "ruff", RUFF),
    "SG": (
        "both",
        "slopgate",
        [str(L / "tools/node_modules/.bin/slopgate"), "--format", "json", "--fail-on", "none", "--no-color"],
    ),
}


def parse(kind, out, base=""):
    """-> {relative file: (ok, [[line, rule], ...])} for files the tool mentions."""
    res = collections.defaultdict(lambda: [True, []])
    if not out.strip():
        return res
    if kind == "slopgate":
        out = out[out.index("{") :]
    d = json.loads(out)
    if kind == "eslint":
        for f in d:
            r = res[os.path.relpath(f["filePath"], ROOT)]
            for m in f["messages"]:
                if m.get("fatal"):
                    r[0] = False
                elif m.get("ruleId") and not m.get("message", "").startswith("Definition for rule"):
                    # rule-less messages are unused-directive reports; "Definition for rule ... was not found" comes
                    # from a disable comment naming a plugin the pack does not load. Neither is a pack finding.
                    r[1].append([m["line"], m["ruleId"]])
    elif kind == "oxlint":
        for x in d.get("diagnostics", []):
            r = res[x["filename"]]
            line = x["labels"][0]["span"]["line"] if x.get("labels") else None
            if x.get("code") and line is not None:
                r[1].append([line, x["code"]])
            elif not x.get("message", "").startswith("Unused eslint-disable directive"):
                r[0] = False  # oxlint reports parse errors without a rule code
    elif kind == "ruff":
        for x in d:
            r = res[os.path.relpath(x["filename"], ROOT)]
            if not x.get("code") or x["code"] == "invalid-syntax":
                r[0] = False
            else:
                r[1].append([x["location"]["row"], x["code"]])
    elif kind == "slopgate":
        for x in d.get("findings", []):
            r = res[os.path.join(base, x["file"])]
            r[1].append([x["start"]["line"], x["ruleId"]])
        for x in d.get("parseErrors", []) if isinstance(d.get("parseErrors"), list) else []:
            res[os.path.join(base, x.get("file", ""))][0] = False
    return res


def run(pack, chunk):
    lg, kind, cmd = PACKS[pack]
    if kind == "slopgate":
        p = subprocess.run(
            cmd[:1] + [chunk] + cmd[1:], check=False, cwd=ROOT, capture_output=True, text=True, timeout=600
        )
        if "{" not in p.stdout:
            raise RuntimeError(f"{chunk}: exit {p.returncode}: {p.stderr[-300:]}")
        res = parse(kind, p.stdout, chunk)
        st = json.loads(p.stdout[p.stdout.index("{") :])["stats"]
        SG_STATS["files"] += st["files"]
        SG_STATS["parseErrors"] += st["parseErrors"]
        return res
    p = subprocess.run(cmd + chunk, check=False, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    if not p.stdout.strip() and p.returncode not in (0, 1):
        raise RuntimeError(f"exit {p.returncode}: {p.stderr[:300]}")
    return parse(kind, p.stdout)


def half(pids, seed):
    pids = sorted(pids)
    random.Random(seed).shuffle(pids)
    return set(pids[: len(pids) // 2])


SG_STATS = {"files": 0, "parseErrors": 0}  # slopgate reports parse errors only as a count per run

ap = argparse.ArgumentParser()
ap.add_argument("files")
ap.add_argument("out")
ap.add_argument("--packs", default=",".join(PACKS))
ap.add_argument("--jobs", type=int, default=8)
ap.add_argument("--chunk", type=int, default=300)
ap.add_argument("--subset-seed", type=int, help="keep a seeded half of the pull requests (PREREG.md, K4)")
a = ap.parse_args()
ROOT = Path(a.files).resolve()
status = json.loads((ROOT / "status.json").read_text())
files = sorted(k.replace("|", "/", 2) for k, s in status.items() if s == "ok")
if a.subset_seed is not None:
    keep = half({f.split("/")[0] for f in files}, a.subset_seed)
    files = [f for f in files if f.split("/")[0] in keep]
Path(a.out).mkdir(parents=True, exist_ok=True)
for pack in a.packs.split(","):
    lg, kind, _ = PACKS[pack]
    mine = [f for f in files if (f.endswith(JS) if lg == "js" else f.endswith(".py") if lg == "py" else True)]
    if kind == "slopgate":
        chunks = sorted({"/".join(f.split("/")[:2]) for f in mine})
    else:
        chunks = [mine[i : i + a.chunk] for i in range(0, len(mine), a.chunk)]
    res, failed = {}, 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = [ex.submit(run, pack, c) for c in chunks]
        for fu, c in zip(futs, chunks):
            try:
                res.update(fu.result())
            except Exception as e:  # a crashed chunk: every file in it counts as not evaluated
                failed += 1
                for f in c if isinstance(c, list) else [f for f in mine if f.startswith(c + "/")]:
                    res[f] = [False, []]
                print(pack, "chunk failed:", repr(e)[:200], flush=True)
    with open(Path(a.out) / f"{pack}.jsonl", "w") as w:
        for f in mine:
            ok, fs = res.get(f, (True, []))
            w.write(json.dumps({"file": f, "ok": ok, "findings": fs}) + "\n")
    if kind == "slopgate":
        (Path(a.out) / f"{pack}_stats.json").write_text(json.dumps(SG_STATS))
        cov = {
            "files": len(mine),
            "not_evaluated_files": sum(1 for f in mine if not res.get(f, (True,))[0]),
            "failed_commit_folders": failed,
        }
        (Path(a.out) / f"{pack}_coverage.json").write_text(json.dumps(cov))
    print(
        pack,
        "files",
        len(mine),
        "not ok",
        sum(1 for f in mine if not res.get(f, (True,))[0]),
        "chunks failed",
        failed,
        flush=True,
    )
