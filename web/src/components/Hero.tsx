import data from "@/data/trellis.json";
import { FILES, PIP_INSTALL, REPO } from "@/data/site";
import { CopyLine } from "./CopyLine";
import { CountUp } from "./motion/CountUp";
import { Typewriter } from "./motion/Typewriter";
import { Pill } from "./ui";

const WAYS = [
  { cmd: "trellis audit .", what: "which agent rules nothing enforces" },
  { cmd: "trellis scan pr.diff", what: "agent slop in one PR, no config" },
  { cmd: "trellis check --base origin/main", what: "fail only when debt goes up" },
  { cmd: "uses: ReviewDebtZero/rd0-trellis@main", what: "comment on every PR" },
];

export function Hero() {
  const s = data.scan;
  return (
    <section id="top" className="grid-bg border-b border-line">
      <div className="mx-auto w-full max-w-6xl px-5 pb-14 pt-16 sm:pt-24">
        <div className="flex flex-wrap items-center gap-2">
          <Pill tone="accent">open source</Pill>
          <Pill>MIT</Pill>
          <Pill>no LLM</Pill>
          <Pill>no API key</Pill>
          <Pill>{s.prs.toLocaleString("en-US")} agent PRs replayed</Pill>
        </div>

        <p className="mt-8 font-mono text-[13px] text-fg-dim">
          <Typewriter text="// trellis — turn agent instructions into checks" />
        </p>

        <h1 className="mt-4 text-balance text-4xl font-bold leading-[1.05] tracking-tight sm:text-6xl">
          Correct it once.
          <br />
          <span className="text-accent">Check it on every PR.</span>
        </h1>

        <p className="mt-6 max-w-2xl text-pretty text-[17px] leading-relaxed text-fg-dim sm:text-lg">
          Your AGENTS.md is a wish list. Coding agents read it, then still add <code>any</code>, a
          &ldquo;workaround for now&rdquo; comment and an unrelated lockfile bump, and a human writes
          the same review comment again. Trellis finds the rules nothing enforces, writes the lint config
          for them, and fails a PR only when it makes things <span className="text-fg">worse</span>.
        </p>

        <div className="mt-8 max-w-xl">
          <CopyLine command={PIP_INSTALL} />
        </div>

        <div className="mt-6 max-w-2xl border border-line">
          <div className="border-b border-line bg-panel-2 px-3 py-1.5 font-mono text-[12.5px] text-fg-faint">
            ways to run
          </div>
          <table className="w-full font-mono text-[13px]">
            <tbody>
              {WAYS.map((w) => (
                <tr key={w.cmd} className="border-b border-line last:border-0">
                  <td className="break-all px-3 py-2 text-fg">{w.cmd}</td>
                  <td className="hidden px-3 py-2 text-right text-fg-faint sm:table-cell">{w.what}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="mt-8 flex flex-wrap items-center gap-3">
          <a
            href={REPO}
            className="glow-accent border border-accent/50 bg-accent/10 px-4 py-2 font-mono text-[15px] text-accent transition-colors hover:bg-accent/15"
          >
            Star on GitHub
          </a>
          <a
            href="#benchmark"
            className="border border-line px-4 py-2 font-mono text-[15px] text-fg-dim transition-colors hover:border-line-bright hover:text-fg"
          >
            See what it catches →
          </a>
        </div>

        <div className="mt-10 flex flex-wrap items-center gap-x-3 gap-y-2 font-mono text-[12.5px] text-fg-faint">
          <span className="text-fg-dim">reads</span>
          {FILES.map((a) => (
            <span key={a} className="border border-line px-2 py-0.5">
              {a}
            </span>
          ))}
        </div>
      </div>

      <StatStrip />
    </section>
  );
}

function StatStrip() {
  const s = data.scan;
  const passing = s.checks.filter((c) => c.pass);
  const maxFar = Math.max(...passing.map((c) => c.far));
  const stats = [
    { to: s.prs, decimals: 0, prefix: "", suffix: "", k: "agent PRs replayed", sub: "from AIDev, 6 agents" },
    { to: s.n_pass, decimals: 0, prefix: "", suffix: ` of ${s.checks.length}`, k: "built-in checks pass", sub: "a bar fixed before the run" },
    { to: maxFar, decimals: 1, prefix: "≤ ", suffix: "", k: "false alarms / 100 PRs", sub: "for the passing checks" },
    { to: 0, decimals: 0, prefix: "$", suffix: "", k: "to run", sub: "no LLM, no API key" },
    { to: 0, decimals: 0, prefix: "", suffix: "", k: "runtime dependencies", sub: "pure Python, 3.9+" },
  ];
  return (
    <div className="border-t border-line bg-panel/50">
      <div className="mx-auto grid w-full max-w-6xl grid-cols-2 divide-line sm:grid-cols-3 lg:grid-cols-5 lg:divide-x">
        {stats.map((x) => (
          <div key={x.k} className="border-b border-line px-5 py-5 lg:border-b-0">
            <p className="font-mono text-3xl font-bold tracking-tight text-note">
              <CountUp to={x.to} decimals={x.decimals} prefix={x.prefix} suffix={x.suffix} />
            </p>
            <p className="mt-1 text-[13px] text-fg-dim">{x.k}</p>
            <p className="mt-0.5 font-mono text-[12.5px] text-fg-faint">{x.sub}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
