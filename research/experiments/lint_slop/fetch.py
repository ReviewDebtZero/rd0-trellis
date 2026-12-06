"""Fetch every JS/TS and Python file version in the sample from raw.githubusercontent.com (no API quota).

Usage: python fetch.py <prepared.pkl> <files dir> [--threads 32]
Writes <files dir>/<pid>/<sha>/<path> and <files dir>/status.json ({"pid|sha|path": "ok" | "skip" | code}).
"""

import argparse
import concurrent.futures as cf
import json
import pickle
import time
import urllib.parse
import urllib.request
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("prepared")
ap.add_argument("files")
ap.add_argument("--threads", type=int, default=32)
a = ap.parse_args()
with open(a.prepared, "rb") as fh:
    d = pickle.load(fh)
root = Path(a.files)
sp = root / "status.json"
status = json.loads(sp.read_text()) if sp.exists() else {}
todo = [k for k in d["versions"] if "|".join(k) not in status or status["|".join(k)] not in ("ok", "skip", 404, "slow")]


def get(k):
    pid, sha, path = k
    out = root / pid / sha / path
    if out.is_file():  # fetched by an earlier, interrupted run
        return k, "ok"
    url = f"https://raw.githubusercontent.com/{d['pr'][pid]['repo']}/{sha}/{urllib.parse.quote(path)}"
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
with cf.ThreadPoolExecutor(a.threads) as ex:
    for i, (k, s) in enumerate(ex.map(get, todo)):
        status["|".join(k)] = s
        if i % 5000 == 0:
            print(i, len(todo), round(time.time() - t0), flush=True)
            sp.write_text(json.dumps(status))
sp.write_text(json.dumps(status))
print({s: list(status.values()).count(s) for s in set(status.values())})
