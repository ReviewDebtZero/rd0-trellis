"""Write web/src/data/trellis.json from research/results/.

Every number on the website comes from this file, so the site cannot drift
from the result files the papers cite. Run it after any re-run:

    python3 web/scripts/make_data.py
"""

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
R = ROOT / "research" / "results"
SCAN = json.loads((R / "scan_v1.json").read_text())
LLM = json.loads((R / "llm_v1.json").read_text())
AUDIT = json.loads((R / "audit_v1.json").read_text())
LINT = json.loads((R / "lint_slop_v1.json").read_text())
VERSION = re.search(r'^version = "([^"]+)"', (ROOT / "packages/rd0-trellis/pyproject.toml").read_text(), re.MULTILINE)[
    1
]

# Pass bar fixed before the run (CHECKLIST.md): at least 5% undone, at most 3 false alarms per 100 PRs.
MIN_UNDONE, MAX_FA = 0.05, 3.0

# (result-file key, display name)
CHECKS = [
    ("scope:new-doc", "New summary/notes document"),
    ("bare-suppression", "Suppression with no reason"),
    ("scope:lockfile", "Lockfile without manifest"),
    ("scope:ci", "CI config change"),
    ("scope:gitignore", "`.gitignore` change"),
    ("workaround-comment", "Workaround comment"),
    ("commented-out-code", "Commented-out code"),
    ("scope:unrelated", "File outside the paths the PR names"),
]
checks = []
for key, name in CHECKS:
    r = SCAN["rules"][key]
    checks.append(
        {
            "key": key,
            "name": name,
            "flags_per_100": round(r["flags_per_100_prs"], 1),
            "undone": round(r["undone_rate"] * 100, 1),
            "undone_lo": round(r["undone_ci95"][0] * 100, 1),
            "undone_hi": round(r["undone_ci95"][1] * 100, 1),
            "far": round(r["false_alarm_prs_per_100_prs"], 1),
            "pass": r["undone_rate"] >= MIN_UNDONE and r["false_alarm_prs_per_100_prs"] <= MAX_FA,
        }
    )

llm_rows = []
for label, key, ours in [
    ("Trellis, the two passing checks", "trellis_passing_two", True),
    ("Trellis, all eight checks", "trellis_all", True),
    ("Haiku, the same eight classes", "llm_trellis_classes", False),
    ("Haiku, all issues including bugs", "llm_all", False),
]:
    g = LLM["groups"][key]
    llm_rows.append(
        {
            "name": label,
            "ours": ours,
            "flagged_pct": round(g["prs_flagged"] / LLM["prs"] * 100),
            "flags_per_100": round(g["flags_per_100_prs"], 1),
            "undone": round(g["undone_rate"] * 100, 1),
            "far": round(g["false_alarm_prs_per_100_prs"], 1),
        }
    )

out = {
    "version": VERSION,
    "scan": {
        "prs": SCAN["prs"],
        "merged": SCAN["merged"],
        "base_line_undone": round(SCAN["base_rate_line_undone"] * 100, 1),
        "base_file_undone": round(SCAN["base_rate_file_reverted"] * 100, 1),
        "agents": SCAN["agents"],
        "min_undone": MIN_UNDONE * 100,
        "max_far": MAX_FA,
        "checks": checks,
        "n_pass": sum(c["pass"] for c in checks),
    },
    "llm": {
        "model": LLM["model"],
        "prs": LLM["prs"],
        "merged": LLM["merged"],
        "base_line_undone": round(LLM["base_rate_line_undone"] * 100, 1),
        "tokens_per_pr": round((LLM["tokens_in"] + LLM["tokens_out"]) / LLM["prs"] / 100) * 100,
        "seconds_per_pr": LLM["mean_seconds"],
        "rows": llm_rows,
    },
    "audit": {
        k: AUDIT[k]
        for k in (
            "sampled",
            "reachable",
            "with_instruction_files",
            "with_rules",
            "repos_with_unenforced_checkable_rule",
        )
    },
}
NAMES = {
    "A1": "dmmulroy/anti-slop",
    "A2": "Cloudflare oxlint-config",
    "A3": "Factory rules",
    "A4": "eslint-plugin-ai-guard",
}
out["lintbench"] = {
    "prs": LINT["prs"],
    "merged": LINT["merged"],
    "anti_slop_pass": LINT["H1_any_anti_slop_pack_passes"],
    "languages": [
        {
            "lang": {"js": "JavaScript / TypeScript", "py": "Python"}[lg],
            "prs": L["prs"],
            "packs": [
                {
                    "id": k,
                    "name": NAMES.get(k, m["label"]),
                    "kind": "stock" if k in ("B1", "B2") else "trellis" if k.startswith("B3") else "anti-slop",
                    "oe": round(m["oe"], 2),
                    "lo": round(m["oe_ci"][0], 2),
                    "hi": round(m["oe_ci"][1], 2),
                    "far": round(m["false_alarms_per_100_prs"], 1),
                    "passes": m["passes"],
                }
                for k, m in sorted(L["packs"].items(), key=lambda kv: -kv[1]["oe"])
            ],
        }
        for lg, L in LINT["languages"].items()
    ],
}
dest = ROOT / "web" / "src" / "data" / "trellis.json"
dest.write_text(json.dumps(out, indent=2) + "\n")
print(
    f"{dest.relative_to(ROOT)}: v{VERSION}, {len(checks)} checks, {out['scan']['n_pass']} pass, {len(llm_rows)} LLM rows"
)
