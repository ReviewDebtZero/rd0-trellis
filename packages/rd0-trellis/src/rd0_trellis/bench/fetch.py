"""Fetch every JS/TS and Python file version in a sample from raw.githubusercontent.com (no API quota).

Writes <files>/<pid>/<sha>/<path> and <files>/status.json: {"pid|sha|path": "ok" | "skip" | "slow" | "err" | code}.
Files over 1 MB, binary files and files with lines over 1,000 characters are skipped. Reruns resume.
"""

from __future__ import annotations

import concurrent.futures as cf
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DONE = ("ok", "skip", 404, "slow")


def fetch(s: dict, files: str, threads: int = 32, log=print) -> dict:
    root = Path(files).resolve()
    root.mkdir(parents=True, exist_ok=True)
    sp = root / "status.json"
    status = json.loads(sp.read_text()) if sp.exists() else {}
    todo = [k for k in s["versions"] if status.get("|".join(k)) not in DONE]

    def get(k):
        pid, sha, path = k
        if any(part in ("", ".", "..") or "/" in part or "\\" in part for part in (pid, sha)):
            return k, "skip"
        base = (root / pid / sha).resolve()
        out = (base / path).resolve()
        try:
            base.relative_to(root)
            out.relative_to(base)
        except ValueError:
            return k, "skip"
        if out.is_file():
            return k, "ok"
        url = f"https://raw.githubusercontent.com/{s['pr'][pid]['repo']}/{sha}/{urllib.parse.quote(path)}"
        for attempt in range(4):
            try:
                t0 = time.time()
                body = b""
                with urllib.request.urlopen(url, timeout=30) as r:
                    while len(body) <= 1_000_000 and time.time() - t0 < 90:
                        part = r.read(65536)
                        if not part:
                            break
                        body += part
                if time.time() - t0 >= 90:
                    return k, "slow"
                if len(body) > 1_000_000 or b"\0" in body or any(len(x) > 1000 for x in body.split(b"\n")):
                    return k, "skip"
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(body)
                return k, "ok"
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503):
                    time.sleep(5 * (attempt + 1))
                    continue
                return k, e.code
            except Exception:
                time.sleep(2 * (attempt + 1))
        return k, "err"

    t0 = time.time()
    with cf.ThreadPoolExecutor(threads) as ex:
        for i, (k, st) in enumerate(ex.map(get, todo), 1):
            status["|".join(k)] = st
            if i % 5000 == 0:
                log(f"{i:,}/{len(todo):,} files, {round(time.time() - t0)} s")
                sp.write_text(json.dumps(status))
    sp.write_text(json.dumps(status))
    counts = {}
    for v in status.values():
        counts[str(v)] = counts.get(str(v), 0) + 1
    return counts
