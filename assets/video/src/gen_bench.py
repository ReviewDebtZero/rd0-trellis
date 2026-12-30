"""Write bench.html: a typed replay of the real `trellis bench` output captured in bench/*.txt (see ../README.md)."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
B = HERE / "bench"


def color(ln: str) -> str:
    if ln.startswith("|") and "| no |" in ln:
        return "#fde68a"
    if ln.startswith("|"):
        return "#c7d2fe"
    return "#e2e8f0"


def out(name, keep=None):
    lines = (B / name).read_text().splitlines()
    if keep:
        lines = [ln for ln in lines if keep(ln)]
    return [["out", ln, color(ln)] for ln in lines]


steps = [
    ["note", "# 200 multi-commit agent PRs from AIDev; the first 200 of the paper's 12,000"],
    ["cmd", "trellis bench sample ~/aidev s.json.gz --sample 200"],
    *out("sample.txt", lambda ln: not ln.startswith("row group")),
    ["gap", 600],
    ["note", "# every JS/TS and Python file version, from raw.githubusercontent.com (no token)"],
    ["cmd", "trellis bench fetch s.json.gz files/"],
    *out("fetch.txt"),
    ["gap", 600],
    ["note", "# any linter that prints JSON: stock ESLint recommended, then the anti-slop oxlint pack"],
    ["cmd", 'trellis bench lint files/ stock.jsonl --lang js --format eslint --cmd "eslint -c rec.mjs -f json"'],
    *out("lint1.txt"),
    ["cmd", 'trellis bench lint files/ antislop.jsonl --lang js --format oxlint --cmd "oxlint -c as.ts -f json"'],
    *out("lint2.txt"),
    ["gap", 600],
    ["note", "# O/E: flagged lines undone later in the PR, over what PR size predicts (1.0 = chance)"],
    ["cmd", "trellis bench score s.json.gz files/ --stock js=stock --pack stock=... --pack antislop=..."],
    *out("score.txt"),
    ["gap", 1500],
    ["note", "# 200 PRs: wide intervals. On all 12,000 no pack passes; stock ESLint 1.46, anti-slop 1.21"],
]
page = """<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="scenes/base.css"><style>
.hd{position:absolute;left:100px;top:50px;font-size:44px;font-weight:800}.hd2{position:absolute;left:100px;top:112px;font-size:25px;color:#cbd5e1}
.win{position:absolute;left:100px;right:100px;top:170px;bottom:50px;background:#0b1220;border:2px solid #334155;border-radius:20px;box-shadow:0 30px 70px rgba(0,0,0,.55);overflow:hidden}
.bar{height:48px;background:#111827;border-bottom:1px solid #1f2937;display:flex;align-items:center;gap:12px;padding-left:22px}.bar i{width:16px;height:16px;border-radius:50%}
.bar span{margin-left:20px;color:#64748b;font-size:20px}
#t{padding:20px 28px;font-size:19px;line-height:1.45;white-space:pre}
.p{color:#34d399}.n{color:#64748b}.cur{display:inline-block;width:11px;height:22px;background:#e2e8f0;vertical-align:-4px;animation:bl 1s steps(1) infinite}@keyframes bl{50%{opacity:0}}
.grad{background:linear-gradient(90deg,#34d399,#60a5fa);-webkit-background-clip:text;color:transparent}
</style></head><body><div class="bg"></div><div class="dots"></div>
<div class="hd">Trellis Bench: <span class="grad">does your anti-slop lint pack catch anything?</span></div>
<div class="hd2">Real output &middot; 200 agent PRs from the public AIDev dataset &middot; CPU only, no API key</div>
<div class="win"><div class="bar"><i style="background:#ef4444"></i><i style="background:#f59e0b"></i><i style="background:#22c55e"></i><span class="mono">~/bench &mdash; bash</span></div><div id="t" class="mono"></div></div>
<script>
const S=__STEPS__;const t=document.getElementById('t');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{await sleep(600);for(const s of S){if(s[0]==='gap'){await sleep(s[1]);continue}
 if(s[0]==='note'){const d=document.createElement('div');d.className='n';t.appendChild(d);for(const ch of s[1]){d.textContent+=ch;await sleep(18)}await sleep(500);continue}
 if(s[0]==='cmd'){const line=document.createElement('div');line.innerHTML='<span class="p">$ </span><span class="c"></span><span class="cur"></span>';t.appendChild(line);const c=line.querySelector('.c');
  for(const ch of s[1]){c.textContent+=ch;await sleep(22)}await sleep(350);line.querySelector('.cur').remove();await sleep(400)}
 else{const d=document.createElement('div');d.style.color=s[2];d.textContent=s[1]||' ';t.appendChild(d);await sleep(s[1].startsWith('|')?700:200)}}
 const line=document.createElement('div');line.innerHTML='<span class="p">$ </span><span class="cur"></span>';t.appendChild(line)})();
</script></body></html>"""
(HERE / "bench.html").write_text(page.replace("__STEPS__", json.dumps(steps)))
print(len(steps), "steps")
