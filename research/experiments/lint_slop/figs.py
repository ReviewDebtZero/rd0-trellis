"""Figures for the lint_slop study from results/lint_slop_v1.json.

Usage: python figs.py <results.json> <out dir>
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

r = json.loads(Path(sys.argv[1]).read_text())
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
NAMES = {"js": "JavaScript / TypeScript", "py": "Python"}

# Figure 1: O/E (undone vs size-matched expectation) and false alarms per pack.
fig, axes = plt.subplots(2, 2, figsize=(9, 5.2), gridspec_kw={"width_ratios": [1, 1]})
for col, lg in enumerate(("js", "py")):
    packs = r["languages"][lg]["packs"]
    keys = [k for k in packs if packs[k]["flagged_units"]]
    keys.sort(key=lambda k: packs[k]["oe"] or 0)
    labels = [f"{packs[k]['label']} ({k})" for k in keys]
    oe = [packs[k]["oe"] for k in keys]
    lo = [packs[k]["oe"] - packs[k]["oe_ci"][0] for k in keys]
    hi = [packs[k]["oe_ci"][1] - packs[k]["oe"] for k in keys]
    colors = ["#2f7d4f" if k[0] in "AP" else "#888888" for k in keys]
    ax = axes[0][col]
    ax.barh(labels, oe, xerr=[lo, hi], color=colors, capsize=2)
    ax.axvline(1.0, color="black", lw=0.8)
    ax.axvline(1.5, color="#b03030", lw=0.8, ls="--")
    ax.set_title(NAMES[lg], fontsize=10)
    ax.set_xlabel("undone vs. size-matched expectation (O/E)", fontsize=8)
    ax.tick_params(labelsize=7)
    ax = axes[1][col]
    ax.barh(labels, [packs[k]["false_alarms_per_100_prs"] for k in keys], color=colors)
    ax.axvline(3, color="#b03030", lw=0.8, ls="--")
    ax.set_xlabel("false alarms per 100 PRs", fontsize=8)
    ax.tick_params(labelsize=7)
fig.tight_layout()
fig.savefig(out / "lint_slop_oe.pdf")
fig.savefig(out / "lint_slop_oe.png", dpi=160)

# Figure 2: undone rate per PR-size bin, flagged lines of each pack vs all added lines.
fig, axes = plt.subplots(1, 2, figsize=(9, 3.2), sharey=True)
for col, lg in enumerate(("js", "py")):
    L = r["languages"][lg]
    bins = list(L["bins"])
    ax = axes[col]
    ax.plot(bins, [L["bins"][b]["undone"] for b in bins], color="black", lw=2.2, label="all added lines")
    for k, m in L["packs"].items():
        if m["flagged_units"]:
            ys = [m["bins"][b]["undone"] for b in bins]
            ax.plot(bins, ys, lw=1, marker="o", ms=3, label=m["label"], ls="-" if k[0] in "AP" else ":")
    ax.set_title(NAMES[lg], fontsize=10)
    ax.set_xlabel("PR size (added lines)", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.legend(fontsize=6, ncol=2)
axes[0].set_ylabel("share of lines later undone", fontsize=8)
fig.tight_layout()
fig.savefig(out / "lint_slop_bins.pdf")
fig.savefig(out / "lint_slop_bins.png", dpi=160)

# Figure 2 for the paper: JS/TS only, one column wide.
L = r["languages"]["js"]
bins = list(L["bins"])
fig, ax = plt.subplots(figsize=(3.5, 2.9))
ax.plot(bins, [L["bins"][b]["undone"] for b in bins], color="black", lw=2.2, label="all added lines")
for k, m in L["packs"].items():
    if m["flagged_units"]:
        ys = [m["bins"][b]["undone"] for b in bins]
        ax.plot(bins, ys, lw=1, marker="o", ms=3, label=m["label"], ls="-" if k[0] in "AP" else ":")
ax.set_xlabel("PR size (added lines)", fontsize=7)
ax.set_ylabel("share of lines later undone", fontsize=7)
ax.tick_params(labelsize=6)
ax.legend(fontsize=5, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.28), frameon=False)
fig.tight_layout()
fig.savefig(out / "lint_slop_bins_js.pdf")
fig.savefig(out / "lint_slop_bins_js.png", dpi=300)
