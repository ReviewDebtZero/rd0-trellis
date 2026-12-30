"""Fetch the JS/TS and Python files of merged PRs at each repository's default branch today (sensitivity S1).

Usage: python fetch_head.py <prepared.pkl> <files dir> <head dir> [--threads 32]
Writes <head dir>/<owner>/<repo>/<path>, <head dir>/status.json ({"owner/repo|path": "ok" | "skip" | code}) and
<head dir>/meta.json (date the snapshot was started; later runs in the same directory keep it).
"""

import argparse
import concurrent.futures as cf
import datetime
import json
import pickle
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("prepared")
ap.add_argument("files")
ap.add_argument("head")
ap.add_argument("--threads", type=int, default=32)
a = ap.parse_args()
with open(a.prepared, "rb") as fh:
    d = pickle.load(fh)
status = json.loads((Path(a.files) / "status.json").read_text())
pairs = sorted(
    {
        (d["pr"][p]["repo"], path)
        for p, _, path in (k.split("|", 2) for k, s in status.items() if s == "ok")
        if d["pr"][p]["merged"]
    }
)
root = Path(a.head)
root.mkdir(parents=True, exist_ok=True)
sp = root / "status.json"
done = json.loads(sp.read_text()) if sp.exists() else {}
todo = [x for x in pairs if "|".join(x) not in done]


def get(x):
    repo, path = x
    url = f"https://raw.githubusercontent.com/{repo}/HEAD/{urllib.parse.quote(path)}"
    for attempt in range(4):
        try:
            t0, body = time.time(), b""
            with urllib.request.urlopen(url, timeout=30) as r:
                while len(body) <= 1_000_000 and time.time() - t0 < 90:
                    part = r.read(65536)
                    if not part:
                        break
                    body += part
            if len(body) > 1_000_000 or time.time() - t0 >= 90:
                return x, "skip"
            out = root / repo / path
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(body)
            return x, "ok"
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503):
                time.sleep(5 * (attempt + 1))
                continue
            return x, e.code
        except Exception:
            time.sleep(2 * (attempt + 1))
    return x, "err"


meta = root / "meta.json"
if not meta.exists():
    meta.write_text(json.dumps({"fetched": datetime.date.today().isoformat(), "ref": "HEAD"}))
with cf.ThreadPoolExecutor(a.threads) as ex:
    for i, (x, s) in enumerate(ex.map(get, todo)):
        done["|".join(x)] = s
        if i % 5000 == 0:
            print(i, len(todo), flush=True)
            sp.write_text(json.dumps(done))
sp.write_text(json.dumps(done))
print({s: list(done.values()).count(s) for s in set(done.values())})
