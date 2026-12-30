"""Score lint packs against the undone-line outcome of a bench sample.

Unit: a distinct non-blank added line text per (PR, file). A unit is *flagged* by a pack when a finding's line is a
line the same commit added, and *undone* when the PR removes that text at least as often as it adds it. O/E is
flagged units undone over the number expected from the undone rate of all units in PRs of the same size bin
(1-50, 51-200, 201-1000, >1000 added lines), so 1.0 means no better than PR size alone. Intervals are a 1,000-draw
bootstrap over PRs. A false alarm is a merged PR with flags and none of them undone.
"""

from __future__ import annotations

import collections
import json
from pathlib import Path

from . import BINS, lang

PASS = {"oe": 1.5, "ci_low": 1.0, "false_alarms": 3.0}


def binof(n: int) -> int:
    return 0 if n <= 50 else 1 if n <= 200 else 2 if n <= 1000 else 3


def wilson(k: int, n: int, z: float = 1.96) -> list:
    if not n:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [round(c - h, 4), round(c + h, 4)]


def _flags(path: str, lg: str, versions: dict) -> tuple:
    """-> ({rule: {(pid, file, line hash)}}, files, files parsed) for one pack's JSONL output."""
    rules = collections.defaultdict(set)
    files_n = ok_n = 0
    for line in Path(path).read_text().splitlines():
        r = json.loads(line)
        p, sha, f = r["file"].split("/", 2)
        if lang(f) != lg:
            continue
        files_n += 1
        ok_n += r["ok"]
        vl = versions.get((p, sha, f), {})
        for ln, rule in r["findings"]:
            if ln in vl:
                rules[rule].add((p, f, vl[ln]))
    return rules, files_n, ok_n


def score(
    s: dict,
    files: str,
    packs: list,
    stock: dict | None = None,
    subset_seed: int | None = None,
    trellis: bool = True,
    boots: int = 1000,
    min_rule_units: int = 30,
    bar: dict | None = None,
) -> dict:
    """packs: [(name, language, JSONL path, label)]. stock: {language: pack name} to compare every other pack with.
    trellis adds Trellis's own line checks, computed from the sample, as a pack named B3<language>."""
    import numpy as np

    from .lint import half

    bar = {**PASS, **(bar or {})}
    stock = stock or {}
    pr, added, removed, versions = s["pr"], s["added"], s["removed"], s["versions"]
    status = json.loads((Path(files) / "status.json").read_text())
    ok_v = {tuple(k.split("|", 2)) for k, v in status.items() if v == "ok"}
    fetch = collections.Counter(str(status.get("|".join(k), "missing")) for k in versions)
    fetched_share = (fetch["ok"] + fetch["skip"]) / max(1, len(versions))
    if subset_seed is not None:
        keep = half({k[0] for k in ok_v}, subset_seed)
        versions = {k: v for k, v in versions.items() if k[0] in keep}
    commented, loose = s["commented"], s["commented_loose"]

    def undone(pid, path, h):
        ad = added.get((pid, path))
        return bool(ad) and removed.get((pid, path), {}).get(h, 0) >= ad.get(h, 0) > 0

    units = {"js": collections.defaultdict(set), "py": collections.defaultdict(set)}
    for (pid, sha, path), lines in versions.items():
        if (pid, sha, path) in ok_v:
            units[lang(path)][pid].update((path, h) for h in lines.values())
    out = {
        "prs": len(pr),
        "merged": sum(m["merged"] for m in pr.values()),
        "file_versions": len(versions),
        "fetch": dict(fetch),
        "fetched_share": round(fetched_share, 4),
        "subset_seed": subset_seed,
        "pass_bar": bar,
        "languages": {},
    }
    rng = np.random.default_rng(0)
    pct = lambda x: [round(float(np.percentile(x, 2.5)), 3), round(float(np.percentile(x, 97.5)), 3)]  # noqa: E731

    def one_language(lg):
        mine = [p for p in packs if p[1] == lg]
        if trellis:
            mine.append((f"B3{lg}", lg, None, "Trellis line checks"))
        pids = sorted(units[lg])
        if not mine or not pids:
            return
        N = len(pids)
        ix = {p: i for i, p in enumerate(pids)}
        binv = np.array([binof(pr[p]["size"]) for p in pids])
        onehot = np.stack([(binv == k).astype(float) for k in range(4)])
        merged = np.array([pr[p]["merged"] for p in pids])
        b_n = np.array([len(units[lg][p]) for p in pids], float)
        b_u = np.array([sum(undone(p, f, h) for f, h in units[lg][p]) for p in pids], float)
        b_c = np.array([sum((p, f, h) in commented for f, h in units[lg][p]) for p in pids], float)
        b_c2 = np.array([sum((p, f, h) in loose for f, h in units[lg][p]) for p in pids], float)
        W = np.stack([np.bincount(rng.integers(0, N, N), minlength=N) for _ in range(boots)]).astype(float)
        rate = lambda w, num: (w @ (onehot * num).T) / np.maximum(w @ (onehot * b_n).T, 1)  # noqa: E731
        one = np.ones((1, N))
        base_u, base_c, base_c2 = rate(one, b_u)[0], rate(one, b_c)[0], rate(one, b_c2)[0]
        base_u_b, base_c_b, base_c2_b = rate(W, b_u), rate(W, b_c), rate(W, b_c2)
        L = out["languages"][lg] = {
            "prs": N,
            "units": int(b_n.sum()),
            "base_undone": round(b_u.sum() / b_n.sum(), 4),
            "base_commented": round(b_c.sum() / b_n.sum(), 5),
            "base_commented_loose": round(b_c2.sum() / b_n.sum(), 5),
            "bins": {
                BINS[k]: {
                    "prs": int((binv == k).sum()),
                    "units": int(b_n[binv == k].sum()),
                    "undone": round(float(base_u[k]), 4),
                    "commented": round(float(base_c[k]), 5),
                }
                for k in range(4)
            },
            "packs": {},
        }

        def oe_boot(fn, fk, base_b):
            return (W @ fk) / np.maximum(((W @ (onehot * fn).T) * base_b).sum(1), 1e-9)

        def metrics(us, boot=True):
            f_n, f_u, f_c, f_c2 = np.zeros(N), np.zeros(N), np.zeros(N), np.zeros(N)
            for p, path, h in us:
                i = ix.get(p)
                if i is None or (path, h) not in units[lg][p]:
                    continue
                f_n[i] += 1
                f_u[i] += undone(p, path, h)
                f_c[i] += (p, path, h) in commented
                f_c2[i] += (p, path, h) in loose
            n, u, c, c2 = f_n.sum(), f_u.sum(), f_c.sum(), f_c2.sum()
            exp_u = float((onehot @ f_n) @ base_u)
            exp_c = float((onehot @ f_n) @ base_c)
            exp_c2 = float((onehot @ f_n) @ base_c2)
            fa = float(((f_n > 0) & (f_u == 0) & merged).sum()) / N * 100
            m = {
                "flagged_units": int(n),
                "flagged_prs": int((f_n > 0).sum()),
                "flags_per_100_prs": round(n / N * 100, 2),
                "undone": round(u / n, 4) if n else None,
                "undone_ci": wilson(int(u), int(n)),
                "oe": round(u / exp_u, 3) if exp_u else None,
                "false_alarms_per_100_prs": round(fa, 2),
                "commented": round(c / n, 5) if n else None,
                "commented_n": int(c),
                "review_oe": round(c / exp_c, 3) if exp_c else None,
                "review_loose_n": int(c2),
                "review_loose_oe": round(c2 / exp_c2, 3) if exp_c2 else None,
                "bins": {
                    BINS[k]: {
                        "flagged": int(f_n[binv == k].sum()),
                        "undone": round(f_u[binv == k].sum() / f_n[binv == k].sum(), 4)
                        if f_n[binv == k].sum()
                        else None,
                        "base": round(float(base_u[k]), 4),
                    }
                    for k in range(4)
                },
            }
            bo = None
            if boot and n:
                bo = oe_boot(f_n, f_u, base_u_b)
                m["oe_ci"] = pct(bo)
                m["review_oe_ci"] = pct(oe_boot(f_n, f_c, base_c_b))
                m["review_loose_oe_ci"] = pct(oe_boot(f_n, f_c2, base_c2_b))
                m["passes"] = bool(
                    m["oe"] is not None
                    and m["oe"] >= bar["oe"]
                    and m["oe_ci"][0] > bar["ci_low"]
                    and fa <= bar["false_alarms"]
                )
            return m, bo

        bootv = {}
        for name, _, path, label in mine:
            if path is None:
                rules = collections.defaultdict(set)
                for p, f, rule, h in s["trellis"]:
                    if lang(f) == lg:
                        rules[rule].add((p, f, h))
                files_n = ok_n = None
            else:
                rules, files_n, ok_n = _flags(path, lg, versions)
            allu = set().union(*rules.values()) if rules else set()
            m, bo = metrics(allu)
            bootv[name] = bo
            m["label"] = label
            if files_n is not None:
                meta_p = Path(path + ".meta.json")
                if meta_p.is_file() and ok_n == files_n:
                    stats = json.loads(meta_p.read_text()).get("slopgate_stats", {})
                    pe = stats.get("parseErrors", 0)
                    if pe and stats.get("files") == files_n:
                        ok_n = max(0, ok_n - pe)
                m["files"], m["parsed_share"] = files_n, round(ok_n / max(1, files_n), 4)
            m["evaluable"] = m.get("parsed_share", 1) >= 0.9
            m["rules"] = {}
            for rule, us in sorted(rules.items()):
                if len(us) >= min_rule_units:
                    rm, _ = metrics(us)
                    rm.pop("bins")
                    m["rules"][rule] = rm
            L["packs"][name] = m
        st = stock.get(lg)
        for name, m in L["packs"].items():
            if st and name != st and bootv.get(name) is not None and bootv.get(st) is not None:
                diff = bootv[name] - bootv[st]
                m["oe_minus_stock_ci"] = pct(diff)
                m["beats_stock"] = bool(np.percentile(diff, 2.5) > 0)
        L["stock"] = st

    for lg in ("js", "py"):
        one_language(lg)
    return out


def table(res: dict) -> str:
    """Markdown summary, one row per pack and language, padded so it also reads aligned in a terminal."""
    head = ["Language", "Pack", "Flagged lines", "Undone", "O/E [95% CI]", "FA /100 PRs", "O/E - stock", "Passes"]
    right = {2, 3, 5}
    body = []
    for lg, L in res["languages"].items():
        for m in L["packs"].values():
            ci, d = m.get("oe_ci"), m.get("oe_minus_stock_ci")
            und = "" if m["undone"] is None else f"{m['undone']:.1%}"
            oe = "" if m["oe"] is None else f"{m['oe']:.2f}"
            if ci:
                oe += f" [{ci[0]:.2f}, {ci[1]:.2f}]"
            gap = f"[{d[0]:+.2f}, {d[1]:+.2f}]" if d else ""
            fa = f"{m['false_alarms_per_100_prs']:.1f}"
            body.append(
                [lg, m["label"], f"{m['flagged_units']:,}", und, oe, fa, gap, "yes" if m.get("passes") else "no"]
            )
    w = [max(len(r[i]) for r in [head, *body]) for i in range(len(head))]

    def row(cells):
        return "| " + " | ".join(c.rjust(w[i]) if i in right else c.ljust(w[i]) for i, c in enumerate(cells)) + " |"

    rule = "|" + "|".join("-" * (w[i] + 1) + ":" if i in right else "-" * (w[i] + 2) for i in range(len(w))) + "|"
    rows = [row(head), rule, *map(row, body), ""]
    for lg, L in res["languages"].items():
        rows.append(f"{lg}: {L['prs']:,} PRs, {L['units']:,} added lines, {L['base_undone']:.1%} undone overall.")
    return "\n".join(rows) + "\n"
