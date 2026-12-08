"""Write generated/bench.tex from research/results/bench_demo.json and bench_repro.json."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parents[1] / "results"
SCREENCAST = r"\url{https://github.com/ReviewDebtZero/rd0-trellis/blob/main/assets/video/bench.mp4}"

d = json.loads((RES / "bench_demo.json").read_text())
r = json.loads((RES / "bench_repro.json").read_text())
s, js = d["seconds"], d["score"]["languages"]["js"]
lint = s["lint_stock"] + s["lint_antislop"]
mins = round(sum(s.values()) / 60)
n_vals = sum(x["values_compared"] for x in r.values())
n_bad = sum(len(x["mismatches"]) for x in r.values())
macros = {
    "demoPRs": f"{js['prs']:,}",
    "demoMin": str(mins),
    "demoLint": str(lint),
    "demoCPUs": str(d["cpus"]),
    "reproVals": str(n_vals),
    "reproBad": str(n_bad),
    "screencastURL": SCREENCAST,
}
demo = (
    rf"On the 200-PR demo sample ({macros['demoPRs']} of them with JS/TS files), the four steps with two packs take "
    rf"about {mins} minutes on {d['cpus']} CPU cores, {lint} seconds of it linting."
)
macros["demoSentence"] = demo
out = HERE / "generated/bench.tex"
out.write_text("".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in macros.items()))
print(out.read_text())
