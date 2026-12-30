"""Numbers and tables for the negative-result paper, from research/results/lint_slop_v1*.json.

Usage: python make_numbers.py   (writes generated/numbers.tex, generated/tab_main.tex, generated/tab_sens.tex)
"""

import json
from pathlib import Path

HERE = Path(__file__).parent
R = HERE.parent.parent / "results"
full = json.loads((R / "lint_slop_v1.json").read_text())
halfp = R / "lint_slop_v1_half.json"
half = json.loads(halfp.read_text()) if halfp.exists() else None
GEN = HERE / "generated"
GEN.mkdir(exist_ok=True)
ROMAN = {
    "A1": "Aone",
    "A2": "Atwo",
    "A3": "Athree",
    "A4": "Afour",
    "A5": "Afive",
    "P1": "Pone",
    "P2": "Ptwo",
    "B1": "Bone",
    "B2": "Btwo",
    "B3js": "Bthreejs",
    "B3py": "Bthreepy",
}
SHORT = {
    "A1": "anti-slop",
    "A2": "Cloudflare oxlint-config",
    "A3": "Factory rules",
    "A4": "ai-guard",
    "A5": "slopgate",
    "P1": "SlopCodeBench Ruff codes",
    "P2": "slopgate",
    "B1": "Stock ESLint recommended",
    "B2": "Ruff defaults",
    "B3js": "Trellis line checks",
    "B3py": "Trellis line checks",
}


def n(x):
    return f"{x:,}".replace(",", "{,}")


def end(x):
    # a bound that rounds to 1.00 or 0.00 but lies on one side of it keeps a third decimal
    near = f"{x:.2f}" in ("1.00", "0.00", "-0.00") and round(x, 3) not in (1.0, 0.0)
    return f"{x:.3f}" if near else f"{x:.2f}"


def ci(c):
    return f"[{end(c[0])}, {end(c[1])}]"


macros = {
    "nPRs": n(full["prs"]),
    "nMerged": n(full["merged"]),
    "nVersions": n(full["file_versions"]),
    "fetchedShare": f"{full['fetched_share'] * 100:.1f}\\%",
}
if full.get("head"):
    hs = full["head"]["status"]
    macros["headPairs"] = n(full["head"]["repo_paths"])
    macros["headGone"] = f"{hs.get('404', 0) / full['head']['repo_paths'] * 100:.0f}\\%"
    macros["headDate"] = full["head"]["fetched"]
packs = {}
for lg, L in full["languages"].items():
    macros[f"nPRs{lg}"] = n(L["prs"])
    macros[f"nUnits{lg}"] = n(L["units"])
    macros[f"baseUndone{lg}"] = f"{L['base_undone'] * 100:.1f}\\%"
    macros[f"sOneUnits{lg}"] = n(L["s1_units"])
    macros[f"sOneBase{lg}"] = f"{L['s1_base_removed'] * 100:.1f}\\%"
    macros[f"baseCommented{lg}"] = f"{L['base_commented'] * 1e4:.1f}"
    for k, m in L["packs"].items():
        packs[k] = (lg, m, "full")
if half:
    for lg, L in half["languages"].items():
        for k in ("A5", "P2"):
            if k in L["packs"]:
                packs[k] = (lg, L["packs"][k], "half")
        for k in ("B1", "B2", "A3"):
            if k in L["packs"]:
                packs[k + "half"] = (lg, L["packs"][k], "half")
for k, (lg, m, src) in packs.items():
    r = ROMAN.get(k, ROMAN.get(k.replace("half", ""), k) + "half")
    macros[f"oe{r}"] = f"{m['oe']:.2f}"
    macros[f"oeci{r}"] = ci(m["oe_ci"])
    macros[f"fa{r}"] = f"{m['false_alarms_per_100_prs']:.1f}"
    macros[f"flagprs{r}"] = (
        f"{m['flagged_prs'] / (full if src == 'full' else half)['languages'][lg]['prs'] * 100:.0f}\\%"
    )
    sv = m.get("sensitivity") or {}
    if sv.get("S1_removed_after_merge"):
        macros[f"sone{r}"] = f"{sv['S1_removed_after_merge']['oe']:.2f}"
        macros[f"soneci{r}"] = ci(sv["S1_removed_after_merge"]["oe_ci"])
    if m.get("review_oe") is not None:
        macros[f"rev{r}"] = f"{m['review_oe']:.2f}"
        macros[f"revci{r}"] = ci(m["review_oe_ci"])
        macros[f"revn{r}"] = n(m.get("commented_n", 0))
    if m.get("oe_minus_stock_ci"):
        macros[f"dstock{r}"] = ci(m["oe_minus_stock_ci"])
    if m.get("oe_minus_stock_ci_bonferroni"):
        macros[f"dstockb{r}"] = ci(m["oe_minus_stock_ci_bonferroni"])
    for sk, sn in (("S1", "sone"), ("review", "rev"), ("S2", "stwo")):
        if (m.get("sensitivity_minus_stock_ci") or {}).get(sk):
            macros[f"d{sn}{r}"] = ci(m["sensitivity_minus_stock_ci"][sk])
    if sv.get("S2_review_loose") and sv["S2_review_loose"].get("oe_ci"):
        macros[f"stwo{r}"] = f"{sv['S2_review_loose']['oe']:.2f}"
        macros[f"stwoci{r}"] = ci(sv["S2_review_loose"]["oe_ci"])
        macros[f"stwon{r}"] = n(sv["S2_review_loose"]["events"])
    macros[f"faM{r}"] = f"{m['false_alarms_per_100_merged_prs']:.1f}"
    macros[f"rawUndone{r}"] = f"{m['undone'] * 100:.1f}\\%"


def nprs(lg, src):
    return (full if src == "full" else half)["languages"][lg]["prs"]


# Packs that flag under 5% of PRs (slopgate on JS/TS) are reported on their own, not in the ranges.
dense = {k for k, (lg, m, src) in packs.items() if m["flagged_prs"] / nprs(lg, src) >= 0.05}
anti = [m for k, (lg, m, s) in packs.items() if k in ("A1", "A2", "A3", "A4", "A5", "P1", "P2") and k in dense]
allp = [m for k, (lg, m, s) in packs.items() if not k.endswith("half") and k in dense]
if "A5" in packs:
    m = packs["A5"][1]
    macros["flagunitsAfive"] = n(m["flagged_units"])
    macros["flagprsnAfive"] = n(m["flagged_prs"])
if "P2" in packs:
    m = packs["P2"][1]
    ph = m["rules"].get("py/phantom-import", {}).get("flagged_units", 0)
    macros["phantomUnitsPtwo"] = n(ph)
    macros["flagunitsPtwo"] = n(m["flagged_units"])
for k in ("B1half", "A3half"):
    if k in packs:
        r = ROMAN[k[:-4]] + "half"
        macros[f"oe{r}"] = f"{packs[k][1]['oe']:.2f}"
        macros[f"oeci{r}"] = ci(packs[k][1]["oe_ci"])
macros["oeAntiMin"] = f"{min(m['oe'] for m in anti):.2f}"
macros["oeAntiMax"] = f"{max(m['oe'] for m in anti):.2f}"
macros["faMin"] = f"{min(m['false_alarms_per_100_prs'] for m in allp):.0f}"
macros["faMax"] = f"{max(m['false_alarms_per_100_prs'] for m in allp):.0f}"
macros["faMergedMin"] = f"{min(m['false_alarms_per_100_merged_prs'] for m in allp):.0f}"
macros["faMergedMax"] = f"{max(m['false_alarms_per_100_merged_prs'] for m in allp):.0f}"
if half:
    for lg, L in half["languages"].items():
        macros[f"nPRshalf{lg}"] = n(L["prs"])
    cov = half["languages"]["py"]["packs"].get("P2", {}).get("slopgate_not_evaluated")
    if cov:
        macros["sgFiles"] = n(cov["files"])
        macros["sgNotEval"] = n(cov["not_evaluated_files"])
        macros["sgFolders"] = n(cov["failed_commit_folders"])
# Sensitivity outcomes, amendment 1: "passes" is O/E >= 1.5 with the interval's lower end above 1 (no false alarms).
spass = []
for k, (_lg, m, src) in packs.items():
    if src != "full":
        continue
    sv = m.get("sensitivity") or {}
    for name, x in (
        ("S1", sv.get("S1_removed_after_merge")),
        ("Review", {"oe": m.get("review_oe"), "oe_ci": m.get("review_oe_ci")}),
        ("S2", sv.get("S2_review_loose")),
    ):
        if x and x.get("oe") is not None and x.get("oe_ci") and x["oe"] >= 1.5 and x["oe_ci"][0] > 1:
            spass.append((k, name))
macros["nSensPass"] = n(len(spass))
macros["sensPassList"] = ", ".join(f"{SHORT[k]} ({nm})" for k, nm in spass)
rules = [
    (k, rk, rm) for lg, L in full["languages"].items() for k, m in L["packs"].items() for rk, rm in m["rules"].items()
]
macros["nRulePairs"] = n(len(rules))
macros["nRulePass"] = n(sum(1 for _, _, rm in rules if rm.get("passes")))
macros["nRuleBelow"] = n(sum(1 for _, _, rm in rules if rm["oe_ci"][1] < 1))
macros["nRuleAbove"] = n(sum(1 for _, _, rm in rules if rm["oe_ci"][0] > 1))
macros["nRuleChanceAbove"] = f"{len(rules) * 0.025:.0f}"
AUTHORED = {"A1": ("anti-slop(",), "A2": ("quality(",), "A3": ("@factory/",), "A4": ("ai-guard/",), "P2": ("py/",)}


def authored(k, rk):
    return rk.startswith(AUTHORED.get(k, ("\0",)))


def base_name(rk):
    """eslint(no-var), no-var and @typescript-eslint/x, typescript(x) name the same rule in ESLint and oxlint."""
    if "(" in rk:
        plug, name = rk[:-1].split("(", 1)
        plug = {"eslint": "", "typescript": "@typescript-eslint/"}.get(plug, plug + "/")
        return plug + name
    return rk


passing = {}
for k, rk, rm in rules:
    if rm.get("passes"):
        passing.setdefault(base_name(rk), []).append((k, rk, rm))
macros["nRulePassDistinct"] = n(len(passing))
macros["nRulePassAuthored"] = n(sum(1 for v in passing.values() if any(authored(k, rk) for k, rk, _ in v)))
macros["nRuleAuthored"] = n(sum(1 for k, rk, _ in rules if authored(k, rk)))
macros["nRuleAuthoredBelow"] = n(sum(1 for k, rk, rm in rules if authored(k, rk) and rm["oe_ci"][1] < 1))
rrows = []
for name, v in sorted(passing.items(), key=lambda kv: -max(x[2]["oe"] for x in kv[1])):
    k, rk, rm = max(v, key=lambda x: x[2]["flagged_units"])
    ids = ", ".join(sorted({x[0] for x in v}))
    mark = "$^\\ast$" if any(authored(x[0], x[1]) for x in v) else ""
    rrows.append(
        f"\\texttt{{{name}}}{mark} & {ids} & {n(rm['flagged_units'])} & {rm['oe']:.2f} {ci(rm['oe_ci'])}"
        f" & {rm['false_alarms_per_100_prs']:.1f}\\\\"
    )
(GEN / "tab_rules.tex").write_text("\n".join(rrows) + "\n")

prow = []
for lg, title in (("js", "JavaScript / TypeScript"), ("py", "Python")):
    prow.append(f"\\multicolumn{{6}}{{l}}{{\\textit{{{title}}}}}\\\\")
    for k, m in full["languages"][lg]["packs"].items():
        rs = m["rules"]
        top_k, top_m = max(rs.items(), key=lambda x: x[1]["flagged_units"])
        share = top_m["flagged_units"] / m["flagged_units"] * 100
        own = m.get("own_rules")
        own_s = f"{own['oe']:.2f} {ci(own['oe_ci'])}" if own else "--"
        tag = k if k[0] in "AP" else k[:2]
        prow.append(
            f"{tag} & {n(m['flagged_units'])} & {m['flagged_prs'] / full['languages'][lg]['prs'] * 100:.0f}\\% & "
            f"{len(rs)} & \\texttt{{{base_name(top_k)}}} ({share:.0f}\\%) & {own_s}\\\\"
        )
        r = ROMAN[k]
        macros[f"topshare{r}"] = f"{share:.0f}\\%"
        macros[f"nrules{r}"] = n(len(rs))
        macros[f"flagunits{r}"] = n(m["flagged_units"])
        if own:
            macros[f"ownoe{r}"] = f"{own['oe']:.2f}"
            macros[f"ownoeci{r}"] = ci(own["oe_ci"])
            macros[f"ownunits{r}"] = n(own["flagged_units"])
            macros[f"ownshare{r}"] = f"{own['flagged_units'] / m['flagged_units'] * 100:.0f}\\%"
(GEN / "tab_pack.tex").write_text("\n".join(prow) + "\n")


def rule_macro(name, k, lg, rk):
    rm = full["languages"][lg]["packs"][k]["rules"][rk]
    macros[f"rule{name}"] = f"{rm['oe']:.2f}"
    macros[f"ruleci{name}"] = ci(rm["oe_ci"])
    macros[f"rulen{name}"] = n(rm["flagged_units"])
    macros[f"rulefa{name}"] = f"{rm['false_alarms_per_100_prs']:.1f}"


rule_macro("AnyCf", "A2", "js", "typescript(no-explicit-any)")
rule_macro("PLC", "P1", "py", "PLC0415")
macros["sizeAdjMax"] = (
    f"{max(abs(m['oe'] - m['undone'] / L['base_undone']) for L in full['languages'].values() for m in L['packs'].values() if m.get('oe') is not None):.2f}"
)


for name, k, lg, rk in (
    ("Spacing", "A1", "js", "anti-slop(require-readable-spacing)"),
    ("Mocking", "A1", "js", "anti-slop(no-module-mocking)"),
    ("AsyncAwait", "A4", "js", "ai-guard/no-async-without-await"),
    ("TestLoc", "A3", "js", "@factory/test-file-location"),
    ("TypesOrg", "A3", "js", "@factory/types-file-organization"),
    ("NoVar", "A2", "js", "eslint(no-var)"),
    ("ArrayType", "A2", "js", "typescript(array-type)"),
    ("NoUndef", "B1", "js", "no-undef"),
    ("Unsanitized", "A4", "js", "ai-guard/no-unsanitized-html"),
    ("SOneZeroOne", "P1", "py", "S101"),
    ("PTZeroNine", "P1", "py", "PT009"),
    ("INPZeroOne", "P1", "py", "INP001"),
    ("UnusedTs", "B1", "js", "@typescript-eslint/no-unused-vars"),
):
    rule_macro(name, k, lg, rk)
if half and "P2" in half["languages"]["py"]["packs"]:
    hm = half["languages"]["py"]["packs"]["P2"]
    nt = hm["rules"].get("py/noop-test")
    if nt:
        macros["ruleNoopTest"] = f"{nt['oe']:.2f}"
        macros["rulenNoopTest"] = n(nt["flagged_units"])
        macros["rulenciNoopTest"] = ci(nt["oe_ci"])
    ph = hm["rules"]["py/phantom-import"]
    macros["rulePhantom"] = f"{ph['oe']:.2f}"
    macros["ruleciPhantom"] = ci(ph["oe_ci"])
    rest = hm["flagged_units"] - ph["flagged_units"]
    macros["nonPhantomPtwo"] = n(rest)
Ljs = full["languages"]["js"]
macros["bigShareUnitsjs"] = f"{Ljs['bins']['>1000']['units'] / Ljs['units'] * 100:.0f}\\%"
big = [m["bins"][">1000"]["flagged"] / m["flagged_units"] for m in Ljs["packs"].values() if m["flagged_units"]]
macros["bigShareFlagMin"] = f"{min(big) * 100:.0f}"
macros["bigShareFlagMax"] = f"{max(big) * 100:.0f}\\%"


def bin_ratio(m, b):
    x = m["bins"][b]
    return x["undone"] / x["base"] if x["undone"] is not None and x["base"] else None


for k in ("A1", "A2", "A3", "A4"):
    if k in Ljs["packs"]:
        st, pk = Ljs["packs"]["B1"], Ljs["packs"][k]
        macros[f"binsBelowStock{ROMAN[k]}"] = str(
            sum(1 for b in st["bins"] if (bin_ratio(pk, b) or 0) < (bin_ratio(st, b) or 0))
        )
macros["binUndoneSmalljs"] = f"{Ljs['bins']['1-50']['undone'] * 100:.1f}\\%"
macros["binUndoneBigjs"] = f"{Ljs['bins']['>1000']['undone'] * 100:.1f}\\%"
robp = R / "lint_slop_v1_robustness.json"
if robp.exists():
    rob = json.loads(robp.read_text())["runs"]
    for run, tag in (("net", "net"), ("fine", "fine"), ("cluster", "clu"), ("noundef", "nu")):
        for lg, L in rob[run]["languages"].items():
            macros[f"{tag}Base{lg}"] = f"{L['base_undone'] * 100:.1f}\\%"
            for k, m in L["packs"].items():
                r = ROMAN[k]
                macros[f"{tag}{r}"] = f"{m['oe']:.2f}"
                macros[f"{tag}ci{r}"] = ci(m["oe_ci"])
                macros[f"{tag}fa{r}"] = f"{m['false_alarms_per_100_prs']:.1f}"
                if m.get("oe_minus_stock_ci"):
                    macros[f"{tag}d{r}"] = ci(m["oe_minus_stock_ci"])
                if m.get("oe_minus_stock_ci_bonferroni"):
                    macros[f"{tag}db{r}"] = ci(m["oe_minus_stock_ci_bonferroni"])
    fp = full["languages"]
    macros["fineMaxDelta"] = (
        f"{max(abs(m['oe'] - fp[lg]['packs'][k]['oe']) for lg, L in rob['fine']['languages'].items() for k, m in L['packs'].items()):.2f}"
    )
    nl = [m for L in rob["net"]["languages"].values() for m in L["packs"].values()]
    macros["netfaMin"] = f"{min(m['false_alarms_per_100_prs'] for m in nl):.0f}"
    macros["netfaMax"] = f"{max(m['false_alarms_per_100_prs'] for m in nl):.0f}"
(GEN / "numbers.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in macros.items()))

rows = []
for lg, title in (("js", "JavaScript / TypeScript"), ("py", "Python")):
    rows.append(f"\\multicolumn{{4}}{{l}}{{\\textit{{{title}}}}}\\\\")
    ks = sorted(
        (k for k, (plg, m, s) in packs.items() if plg == lg and not k.endswith("half")),
        key=lambda k: -packs[k][1]["oe"],
    )
    for k in ks:
        m, s = packs[k][1], packs[k][2]
        tag = k if k[0] in "AP" else f"{k[:2]} (base)"
        star = "$^\\dagger$" if s == "half" else ""
        rows.append(
            f"{SHORT[k]}{star} & {tag} & {m['oe']:.2f} {ci(m['oe_ci']) if m['oe_ci'] != [0, 0] else '(none undone)'} & {m['false_alarms_per_100_prs']:.1f}\\\\"
        )
(GEN / "tab_main.tex").write_text("\n".join(rows) + "\n")

srows = []
for lg, title in (("js", "JavaScript / TypeScript"), ("py", "Python")):
    srows.append(f"\\multicolumn{{4}}{{l}}{{\\textit{{{title}}}}}\\\\")
    ks = sorted(
        (k for k, (plg, m, s) in packs.items() if plg == lg and not k.endswith("half")),
        key=lambda k: -packs[k][1]["oe"],
    )
    for k in ks:
        m, s = packs[k][1], packs[k][2]
        sv = m.get("sensitivity") or {}
        s1, s2 = sv.get("S1_removed_after_merge"), sv.get("S2_review_loose")
        f = lambda x: f"{x['oe']:.2f} {ci(x['oe_ci'])}" if x and x.get("oe") is not None else "--"  # noqa: E731
        rv = f"{m['review_oe']:.2f} ({m.get('commented_n', 0)})" if m.get("review_oe") is not None else "--"
        star = "$^\\dagger$" if s == "half" else ""
        srows.append(f"{SHORT[k]}{star} & {f(s1)} & {rv} & {f(s2)}\\\\")
(GEN / "tab_sens.tex").write_text("\n".join(srows) + "\n")
print(len(macros), "macros")
