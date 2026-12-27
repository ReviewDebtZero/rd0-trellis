"""Score every pack against the pre-registered outcome (PREREG.md) and write one JSON file.

Usage: python score.py <prepared.pkl> <files dir> <lint dir> <out.json>
"""

import argparse
import collections
import hashlib
import json
import pickle
import random
from pathlib import Path

import numpy as np

JS = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs")
BINS = ["1-50", "51-200", "201-1000", ">1000"]
FINE_BINS = ["1-50", "51-200", "201-1000", "1001-5000", "5001-20000", ">20000"]
PACKS = {  # id -> (language, source file, label)
    "A1": ("js", "A1", "anti-slop (oxlint)"),
    "A2": ("js", "A2", "@cloudflare/oxlint-config"),
    "A3": ("js", "A3", "@factory/eslint-plugin rules"),
    "A4": ("js", "A4", "eslint-plugin-ai-guard"),
    "A5": ("js", "SG", "slopgate"),
    "B1": ("js", "B1", "stock ESLint recommended"),
    "B3js": ("js", None, "Trellis line checks"),
    "P1": ("py", "P1", "SlopCodeBench Ruff codes"),
    "P2": ("py", "SG", "slopgate"),
    "B2": ("py", "B2", "Ruff defaults"),
    "B3py": ("py", None, "Trellis line checks"),
}
STOCK = {"js": "B1", "py": "B2"}
ANTI = {"A1", "A2", "A3", "A4", "A5", "P1", "P2"}
# Exploratory (added after the primary results): the rules a pack wrote itself, without the stock rules it also runs.
OWN = {
    "A1": ("anti-slop(",),
    "A2": ("quality(",),
    "A3": ("@factory/",),
    "A4": ("ai-guard/",),
    "P2": ("py/",),
}


def lang(path):
    return "js" if path.endswith(JS) else "py" if path.endswith(".py") else None


def binof(n):
    if n <= 1000 or not FINE:
        return 0 if n <= 50 else 1 if n <= 200 else 2 if n <= 1000 else 3
    return 3 if n <= 5000 else 4 if n <= 20000 else 5


def wilson(k, n, z=1.96):
    if not n:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [round(c - h, 4), round(c + h, 4)]


ap = argparse.ArgumentParser()
ap.add_argument("prepared")
ap.add_argument("files")
ap.add_argument("lint")
ap.add_argument("out")
ap.add_argument("--subset-seed", type=int, help="score only the seeded half of pull requests used by lint.py (K4)")
ap.add_argument("--skip", default="", help="comma-separated lint files to leave out, e.g. SG")
ap.add_argument("--head", help="dir from fetch_head.py; adds sensitivity outcome S1 (removed after merge)")
# Exploratory robustness checks, added after peer review; the defaults give the pre-registered analysis.
ap.add_argument("--net", help="pickle from prepare_net.py: score the per-commit net 'undone' outcome instead")
ap.add_argument("--fine-bins", action="store_true", help="split the >1000 size bin into 1001-5000, 5001-20000, >20000")
ap.add_argument("--cluster-repo", action="store_true", help="bootstrap repositories instead of pull requests")
ap.add_argument("--drop-rule", action="append", default=[], help="PACK:RULE to leave out, e.g. B1:no-undef")
a = ap.parse_args()
FINE = a.fine_bins
if FINE:
    BINS = FINE_BINS
K = len(BINS)
DROP = {tuple(x.split(":", 1)) for x in a.drop_rule}
with open(a.prepared, "rb") as fh:
    d = pickle.load(fh)
status = json.loads((Path(a.files) / "status.json").read_text())
pr, added, removed, versions = d["pr"], d["added"], d["removed"], d["versions"]
ok_v = {tuple(k.split("|", 2)) for k, s in status.items() if s == "ok"}
SKIP = set(filter(None, a.skip.split(",")))
if a.subset_seed is not None:  # same half as lint.py --subset-seed: pull requests with a fetched file
    pool = sorted({k[0] for k in ok_v})
    random.Random(a.subset_seed).shuffle(pool)
    keep = set(pool[: len(pool) // 2])
    versions = {k: v for k, v in versions.items() if k[0] in keep}
    pr = {p: m for p, m in pr.items() if p in keep}
fetch = collections.Counter(str(status.get("|".join(k), "missing")) for k in versions)
fetched_share = (fetch["ok"] + fetch["skip"]) / max(1, len(versions))


def undone(pid, path, h):
    ad = added.get((pid, path))
    return bool(ad) and removed.get((pid, path), {}).get(h, 0) >= ad.get(h, 0) > 0


if a.net:
    with open(a.net, "rb") as fh:
        net = pickle.load(fh)
    npos, nneg = net["pos"], net["neg"]

    def undone(pid, path, h):  # noqa: F811
        ad = npos.get((pid, path))
        return bool(ad) and nneg.get((pid, path), {}).get(h, 0) >= ad.get(h, 0) > 0


units = {"js": collections.defaultdict(set), "py": collections.defaultdict(set)}
for (pid, sha, path), lines in versions.items():
    if (pid, sha, path) in ok_v:
        units[lang(path)][pid].update((path, h) for h in lines.values())
commented = d["commented"]
commented_loose = d.get("commented_loose", set())
head_status = json.loads((Path(a.head) / "status.json").read_text()) if a.head else {}
head_cache = {}


def h(text):
    return int.from_bytes(hashlib.blake2b(text.strip().encode(), digest_size=8).digest(), "big")


def head_lines(repo, path):
    k = (repo, path)
    if k not in head_cache:
        ok = head_status.get(f"{repo}|{path}") == "ok"
        text = (Path(a.head) / repo / path).read_text(errors="replace") if ok else None
        head_cache[k] = {h(x) for x in text.splitlines() if x.strip()} if text is not None else None
    return head_cache[k]


def s1(pid, path, hh):
    """1 if a line that survived its merged PR is gone from the default branch today, 0 if still there, None if n/a."""
    if not a.head or not pr[pid]["merged"] or undone(pid, path, hh):
        return None
    hl = head_lines(pr[pid]["repo"], path)
    return None if hl is None else int(hh not in hl)


out = {
    "prs": len(pr),
    "merged": sum(m["merged"] for m in pr.values()),
    "file_versions": len(versions),
    "fetch": dict(fetch),
    "fetched_share": round(fetched_share, 4),
    "K1_stop": fetched_share < 0.6,
    "languages": {},
}
if a.head:
    out["head"] = {
        **json.loads((Path(a.head) / "meta.json").read_text()),
        "repo_paths": len(head_status),
        "status": dict(collections.Counter(str(v) for v in head_status.values())),
    }


def score_language(lg, rng):
    pids = sorted(units[lg])
    N = len(pids)
    ix = {p: i for i, p in enumerate(pids)}
    binv = np.array([binof(pr[p]["size"]) for p in pids])
    onehot = np.stack([(binv == k).astype(float) for k in range(K)])
    merged = np.array([pr[p]["merged"] for p in pids])
    b_n = np.array([len(units[lg][p]) for p in pids], float)
    b_u = np.array([sum(undone(p, path, h) for path, h in units[lg][p]) for p in pids], float)
    b_c = np.array([sum((p, path, h) in commented for path, h in units[lg][p]) for p in pids], float)
    b_c2 = np.array([sum((p, path, h) in commented_loose for path, h in units[lg][p]) for p in pids], float)
    s1v = [[s1(p, path, h) for path, h in units[lg][p]] for p in pids]
    b_sn = np.array([sum(x is not None for x in v) for v in s1v], float)
    b_su = np.array([sum(x or 0 for x in v) for v in s1v], float)
    if a.cluster_repo:
        repos = sorted({pr[p]["repo"] for p in pids})
        rmap = {r: i for i, r in enumerate(repos)}
        rix = np.array([rmap[pr[p]["repo"]] for p in pids])
        R_ = len(repos)
        W = np.stack([np.bincount(rng.integers(0, R_, R_), minlength=R_)[rix] for _ in range(1000)]).astype(float)
    else:
        W = np.stack([np.bincount(rng.integers(0, N, N), minlength=N) for _ in range(1000)]).astype(float)
    rate = lambda w, num: (w @ (onehot * num).T) / np.maximum(w @ (onehot * b_n).T, 1)  # noqa: E731
    base_u_boot, base_c_boot = rate(W, b_u), rate(W, b_c)
    one = np.ones((1, N))
    base_u, base_c = rate(one, b_u)[0], rate(one, b_c)[0]
    base_c2, base_c2_boot = rate(one, b_c2)[0], rate(W, b_c2)
    srate = lambda w: (w @ (onehot * b_su).T) / np.maximum(w @ (onehot * b_sn).T, 1)  # noqa: E731
    base_s, base_s_boot = srate(one)[0], srate(W)
    L = out["languages"][lg] = {
        "prs": N,
        "units": int(b_n.sum()),
        "base_undone": round(b_u.sum() / b_n.sum(), 4),
        "base_commented": round(b_c.sum() / b_n.sum(), 5),
        "base_commented_loose": round(b_c2.sum() / b_n.sum(), 5),
        "s1_units": int(b_sn.sum()),
        "s1_base_removed": round(b_su.sum() / max(1, b_sn.sum()), 4),
        "bins": {
            BINS[k]: {
                "prs": int((binv == k).sum()),
                "units": int(b_n[binv == k].sum()),
                "undone": round(float(base_u[k]), 4),
                "commented": round(float(base_c[k]), 5),
            }
            for k in range(K)
        },
        "packs": {},
    }

    def ratio(fn, fk, base, base_boot, boots=None, key=None):
        if not fn.sum():
            return None
        exp = float((onehot @ fn) @ base)
        bo = (W @ fk) / np.maximum(((W @ (onehot * fn).T) * base_boot).sum(1), 1e-9)
        if boots is not None:
            boots[key] = bo
        return {
            "units": int(fn.sum()),
            "events": int(fk.sum()),
            "rate": round(float(fk.sum() / fn.sum()), 4),
            "oe": round(float(fk.sum()) / exp, 3) if exp else None,
            "oe_ci": [round(float(np.percentile(bo, 2.5)), 3), round(float(np.percentile(bo, 97.5)), 3)],
        }

    def metrics(us, boot=True):
        f_n, f_u, f_c = np.zeros(N), np.zeros(N), np.zeros(N)
        f_c2, f_sn, f_su = np.zeros(N), np.zeros(N), np.zeros(N)
        for p, path, h in us:
            i = ix.get(p)
            if i is None or (path, h) not in units[lg][p]:
                continue
            f_n[i] += 1
            f_u[i] += undone(p, path, h)
            f_c[i] += (p, path, h) in commented
            f_c2[i] += (p, path, h) in commented_loose
            v = s1(p, path, h)
            if v is not None:
                f_sn[i] += 1
                f_su[i] += v
        n, u, c = f_n.sum(), f_u.sum(), f_c.sum()
        exp_u = float((onehot @ f_n) @ base_u)
        exp_c = float((onehot @ f_n) @ base_c)
        fa_n = float(((f_n > 0) & (f_u == 0) & merged).sum())
        fa = fa_n / N * 100
        m = {
            "flagged_units": int(n),
            "flagged_prs": int((f_n > 0).sum()),
            "flags_per_100_prs": round(n / N * 100, 2),
            "undone": round(u / n, 4) if n else None,
            "undone_ci": wilson(int(u), int(n)),
            "oe": round(u / exp_u, 3) if exp_u else None,
            "false_alarms_per_100_prs": round(fa, 2),
            "false_alarms_per_100_merged_prs": round(fa_n / max(1, merged.sum()) * 100, 2),
            "flagged_merged_prs": int(((f_n > 0) & merged).sum()),
            "commented": round(c / n, 5) if n else None,
            "commented_n": int(c),
            "review_oe": round(c / exp_c, 3) if exp_c else None,
            "bins": {
                BINS[k]: {
                    "flagged": int(f_n[binv == k].sum()),
                    "undone": round(f_u[binv == k].sum() / f_n[binv == k].sum(), 4) if f_n[binv == k].sum() else None,
                    "base": round(float(base_u[k]), 4),
                }
                for k in range(K)
            },
        }
        bo, sb = None, {}
        if boot and n:
            e = ((W @ (onehot * f_n).T) * base_u_boot).sum(1)
            bo = (W @ f_u) / np.maximum(e, 1e-9)
            m["oe_ci"] = [round(float(np.percentile(bo, 2.5)), 3), round(float(np.percentile(bo, 97.5)), 3)]
            ec = ((W @ (onehot * f_n).T) * base_c_boot).sum(1)
            bc = (W @ f_c) / np.maximum(ec, 1e-9)
            sb["review"] = bc
            m["review_oe_ci"] = [round(float(np.percentile(bc, 2.5)), 3), round(float(np.percentile(bc, 97.5)), 3)]
            m["passes"] = bool(m["oe"] >= 1.5 and m["oe_ci"][0] > 1.0 and fa <= 3)
            m["sensitivity"] = {
                "S1_removed_after_merge": ratio(f_sn, f_su, base_s, base_s_boot, sb, "S1"),
                "S2_review_loose": ratio(f_n, f_c2, base_c2, base_c2_boot, sb, "S2"),
            }
        return m, (bo, sb)

    boots, sboots = {}, {}
    for pk, (plg, src, label) in PACKS.items():
        if plg != lg:
            continue
        rules = collections.defaultdict(set)
        files_n = ok_n = 0
        if src is None:
            for p, path, rule, h in d["trellis"]:
                if lang(path) == lg:
                    rules[rule].add((p, path, h))
        else:
            fp = Path(a.lint) / f"{src}.jsonl"
            if src in SKIP or not fp.exists():
                continue
            for line in fp.read_text().splitlines():
                r = json.loads(line)
                p, sha, path = r["file"].split("/", 2)
                if lang(path) != lg or (a.subset_seed is not None and p not in keep):
                    continue
                files_n += 1
                ok_n += r["ok"]
                vl = versions.get((p, sha, path), {})
                for ln, rule in r["findings"]:
                    if ln in vl:
                        rules[rule].add((p, path, vl[ln]))
        for x in [r for r in rules if (pk, r) in DROP]:
            del rules[x]
        allu = set().union(*rules.values()) if rules else set()
        m, (bo, sb) = metrics(allu)
        boots[pk], sboots[pk] = bo, sb
        m["label"] = label
        if src == "SG":
            st = json.loads((Path(a.lint) / "SG_stats.json").read_text())
            m["parsed_share_all_languages"] = round(1 - st["parseErrors"] / max(1, st["files"]), 4)
            m["slopgate_stats_all_languages"] = st
            cov = Path(a.lint) / "SG_coverage.json"
            if cov.exists():
                m["slopgate_not_evaluated"] = json.loads(cov.read_text())
        elif src:
            m["files"], m["parsed_share"] = files_n, round(ok_n / max(1, files_n), 4)
        m["evaluable"] = m.get("parsed_share", m.get("parsed_share_all_languages", 1)) >= 0.9
        m["rules"] = {}
        for rule, us in sorted(rules.items()):
            if len(us) >= 30:
                rm, _ = metrics(us)
                rm.pop("bins")
                m["rules"][rule] = rm
        if pk in OWN:
            own = set().union(*(us for rule, us in rules.items() if rule.startswith(OWN[pk])))
            m["own_rules"], _ = metrics(own)
            m["own_rules"].pop("sensitivity", None)
        L["packs"][pk] = m
    st = STOCK[lg]
    compared = [pk for pk in L["packs"] if pk in ANTI and boots.get(pk) is not None and boots.get(st) is not None]
    q = 2.5 / max(1, len(compared))  # Bonferroni over this language's comparisons with stock (added after review)
    ci = lambda x, lo=2.5: [round(float(np.percentile(x, lo)), 3), round(float(np.percentile(x, 100 - lo)), 3)]  # noqa: E731
    for pk in compared:
        diff = boots[pk] - boots[st]
        L["packs"][pk]["oe_minus_stock_ci"] = ci(diff)
        L["packs"][pk]["beats_stock"] = bool(np.percentile(diff, 2.5) > 0)
        L["packs"][pk]["oe_minus_stock_ci_bonferroni"] = ci(diff, q)
        L["packs"][pk]["sensitivity_minus_stock_ci"] = {
            k: ci(sboots[pk][k] - sboots[st][k]) for k in ("S1", "review", "S2") if k in sboots[pk] and k in sboots[st]
        }
    L["bonferroni_comparisons"] = len(compared)


rng = np.random.default_rng(0)
for lg in ("js", "py"):
    score_language(lg, rng)

out["H1_any_anti_slop_pack_passes"] = any(
    m.get("passes") and m["evaluable"] for L in out["languages"].values() for k, m in L["packs"].items() if k in ANTI
)
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
Path(a.out).write_text(json.dumps(out, indent=1))
print(
    json.dumps(
        {
            lg: {
                k: (
                    m["flagged_units"],
                    m["undone"],
                    m["oe"],
                    m.get("oe_ci"),
                    m["false_alarms_per_100_prs"],
                    m.get("passes"),
                )
                for k, m in L["packs"].items()
            }
            for lg, L in out["languages"].items()
        },
        indent=0,
    )
)
