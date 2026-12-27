"""Run one lint pack on the fetched file versions and write one JSONL line per file the pack covers:
{"file": "<pid>/<sha>/<path>", "ok": bool, "findings": [[line, rule], ...]}. "ok" is false on a parse error.

The command is run from the files directory with relative paths appended, so configs that resolve paths from the
working directory behave the same for every file. Its JSON output is read in one of four formats.
"""

from __future__ import annotations

import collections
import concurrent.futures as cf
import json
import os
import random
import shlex
import subprocess
from pathlib import Path

from . import lang

FORMATS = ("eslint", "oxlint", "ruff", "slopgate")


def parse(fmt: str, out: str, root: str, base: str = "") -> dict:
    """-> {relative path: [ok, [[line, rule], ...]]} for the files the tool mentions."""
    res = collections.defaultdict(lambda: [True, []])
    if not out.strip():
        return res
    if fmt == "slopgate":
        out = out[out.index("{") :]
    d = json.loads(out)
    rel = lambda f: (os.path.relpath(f, root) if os.path.isabs(f) else os.path.normpath(f)).replace(os.sep, "/")  # noqa: E731
    if fmt == "eslint":
        for f in d:
            r = res[rel(f["filePath"])]
            for m in f["messages"]:
                if m.get("fatal"):
                    r[0] = False
                # Rule-less messages are unused-directive reports; "Definition for rule ... was not found" comes from a
                # disable comment naming a plugin the pack does not load. Neither is a finding of the pack.
                elif m.get("ruleId") and not m.get("message", "").startswith("Definition for rule"):
                    r[1].append([m["line"], m["ruleId"]])
    elif fmt == "oxlint":
        for x in d.get("diagnostics", []):
            r = res[rel(x["filename"])]
            line = x["labels"][0]["span"]["line"] if x.get("labels") else None
            if x.get("code") and line is not None:
                r[1].append([line, x["code"]])
            elif not x.get("message", "").startswith("Unused eslint-disable directive"):
                r[0] = False  # oxlint reports parse errors without a rule code
    elif fmt == "ruff":
        for x in d:
            r = res[rel(x["filename"])]
            if not x.get("code") or x["code"] == "invalid-syntax":
                r[0] = False
            else:
                r[1].append([x["location"]["row"], x["code"]])
    elif fmt == "slopgate":
        for x in d.get("findings", []):
            res[os.path.join(base, x["file"]).replace(os.sep, "/")][1].append([x["start"]["line"], x["ruleId"]])
        for x in d.get("parseErrors", []) if isinstance(d.get("parseErrors"), list) else []:
            res[os.path.join(base, x.get("file", "")).replace(os.sep, "/")][0] = False
    else:
        raise ValueError(f"unknown format {fmt!r}; use one of {', '.join(FORMATS)}")
    return res


def half(pids, seed: int) -> set:
    """The seeded half of the PRs used when a pack is too slow for the full sample."""
    pids = sorted(pids)
    random.Random(seed).shuffle(pids)
    return set(pids[: len(pids) // 2])


def run(
    files: str,
    out: str,
    cmd: str,
    fmt: str,
    language: str,
    jobs: int = 8,
    chunk: int = 200,
    subset_seed: int | None = None,
    log=print,
) -> dict:
    root = Path(files).resolve()
    status = json.loads((root / "status.json").read_text())
    all_ok = sorted(k.replace("|", "/", 2) for k, v in status.items() if v == "ok")
    todo = [f for f in all_ok if lang(f) and language in (lang(f), "both")]
    if subset_seed is not None:
        keep = half({f.split("/", 1)[0] for f in all_ok}, subset_seed)
        todo = [f for f in todo if f.split("/", 1)[0] in keep]
    argv = shlex.split(cmd)
    if fmt == "slopgate":  # slopgate takes one directory per run
        chunks = sorted({"/".join(f.split("/", 2)[:2]) for f in todo})
    else:
        chunks = [todo[i : i + chunk] for i in range(0, len(todo), chunk)]
    stats = {"files": 0, "parseErrors": 0}  # slopgate reports parse errors only as a count per run

    def one(c):
        if fmt == "slopgate":
            p = subprocess.run(
                argv[:1] + [c] + argv[1:], check=False, cwd=root, capture_output=True, text=True, timeout=600
            )
            if "{" not in p.stdout:
                raise RuntimeError(f"{c}: exit {p.returncode}: {p.stderr[-300:]}")
            st = json.loads(p.stdout[p.stdout.index("{") :]).get("stats", {})
            stats["files"] += st.get("files", 0)
            stats["parseErrors"] += st.get("parseErrors", 0)
            return parse(fmt, p.stdout, str(root), c)
        p = subprocess.run(argv + c, check=False, cwd=root, capture_output=True, text=True, timeout=1800)
        if not p.stdout.strip() and p.returncode not in (0, 1):
            raise RuntimeError(f"exit {p.returncode}: {p.stderr[:300]}")
        return parse(fmt, p.stdout, str(root))

    res, failed = {}, 0
    with cf.ThreadPoolExecutor(jobs) as ex:
        futs = [ex.submit(one, c) for c in chunks]
        for i, (fu, c) in enumerate(zip(futs, chunks), 1):
            try:
                res.update(fu.result())
            except Exception as e:  # a failed chunk, or slopgate matching no files: its files are not evaluated
                failed += 1
                for f in c if isinstance(c, list) else [f for f in todo if f.startswith(c + "/")]:
                    res[f] = [False, []]
                log(f"chunk failed: {e!r:.200}")
            if i % 50 == 0:
                log(f"{i}/{len(chunks)} chunks")
    with open(out, "w") as fh:
        for f in todo:  # files a tool does not mention were linted and had no findings
            ok, fs = res.get(f, (True, []))
            fh.write(json.dumps({"file": f, "ok": ok, "findings": fs}) + "\n")
    summary = {
        "files": len(todo),
        "not_ok": sum(1 for f in todo if not res.get(f, (True,))[0]),
        "findings": sum(len(res.get(f, (True, []))[1]) for f in todo),
        "chunks_failed": failed,
    }
    if fmt == "slopgate":
        summary["slopgate_stats"] = stats
    Path(out + ".meta.json").write_text(json.dumps({"cmd": cmd, "format": fmt, "language": language, **summary}))
    return summary
