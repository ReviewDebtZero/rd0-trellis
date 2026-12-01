"""Paired before/after on the same clones: which checkable statements changed status between two trellis builds.
Usage: python compare.py AUDIT_DIR (expects AUDIT_DIR/base/*.json from run_audits.sh with BASE_TRELLIS) OUT_JSON"""
import collections
import glob
import json
import os
import pathlib
import sys

src, out = sys.argv[1], sys.argv[2]
moves, by_enforcer, repos = collections.Counter(), collections.Counter(), 0
for f in sorted(glob.glob(os.path.join(src, "*.json"))):
    b = os.path.join(src, "base", os.path.basename(f))
    if not os.path.exists(b):
        continue
    try:
        new, old = (json.loads(pathlib.Path(x).read_text()) for x in (f, b))
    except ValueError:
        continue
    repos += 1
    before = {(i["file"], i["line"], i["text"]): i for i in old["items"]}
    for i in new["items"]:
        o = before.get((i["file"], i["line"], i["text"]))
        if o is None:
            continue
        moves[(o["status"], i["status"])] += 1
        if o["status"] == "enforceable" and i["status"] == "enforced":
            by_enforcer[(i["tool"], i.get("detail", {}).get("enforced_by", ""))] += 1
res = {"repos": repos, "status_moves": {f"{a}->{b}": n for (a, b), n in sorted(moves.items()) if a != b},
       "newly_enforced_by": {f"{t}/{e}": n for (t, e), n in by_enforcer.most_common()}}
with open(out, "w") as fh:
    json.dump(res, fh, indent=2)
print(json.dumps(res, indent=2))
