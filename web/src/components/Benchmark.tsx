"use client";

import data from "@/data/trellis.json";
import { AIDEV, PAPERS } from "@/data/site";
import { useInView } from "@/lib/motion";
import { Heading, Section } from "./ui";

const S = data.scan;
const L = data.llm;
const MAX_FAR = 18;

export function Benchmark() {
  return (
    <Section id="benchmark" index="02" label="does it catch anything?">
      <Heading lead={`${S.n_pass} of ${S.checks.length} built-in checks pass.`} accent="We say which." />
      <p className="mt-4 max-w-3xl text-[15px] leading-relaxed text-fg-dim">
        We replayed <code>trellis scan</code> on {S.prs.toLocaleString("en-US")} agent PRs with at least
        two commits from the public{" "}
        <a href={AIDEV} className="text-fg underline underline-offset-2 hover:text-accent">AIDev</a>{" "}
        dataset ({S.merged.toLocaleString("en-US")} merged). A flag counts as <span className="text-fg">undone</span>{" "}
        when a later commit in the same PR removed the flagged line or cancelled the file&rsquo;s changes. A{" "}
        <span className="text-fg">false alarm</span> is a merged PR where none of that check&rsquo;s flags
        were undone. The pass bar was fixed before the run: at least {S.min_undone}% undone and at most{" "}
        {S.max_far} false alarms per 100 PRs. For comparison, {S.base_line_undone}% of all added lines are
        undone.
      </p>
      <FarChart />
      <ScanTable />
      <LlmTable />
      <p className="mt-6 max-w-3xl border-l-2 border-note/50 bg-note/[0.04] px-4 py-3 text-[13px] leading-relaxed text-fg-dim">
        <span className="font-mono text-note">honest note · </span>
        On the LLM subset {L.base_line_undone}% of added lines are undone anyway, so neither reviewer
        predicts corrections much better than chance. The difference is noise: Haiku comments on most PRs.
        Trellis is free, offline and deterministic. Haiku can raise logic
        bugs Trellis cannot, which this proxy measures poorly. False alarms are an upper bound, since some
        surviving flags were real problems a team accepted.{" "}
        <a href={PAPERS.research} className="text-fg underline underline-offset-2 hover:text-accent">Scripts and raw results →</a>
      </p>
    </Section>
  );
}

function FarChart() {
  const { ref, inView } = useInView<HTMLElement>();
  const bar = (S.max_far / MAX_FAR) * 100;
  return (
    <figure ref={ref} className="mt-8 border border-line bg-panel p-5">
      <figcaption className="font-mono text-[12.5px] text-fg-dim">
        false alarms per 100 PRs, by check — the dashed line is the pass bar ({S.max_far})
      </figcaption>
      <div className="mt-5 space-y-2.5">
        {[...S.checks].sort((a, b) => a.far - b.far).map((c) => (
          <div key={c.key} className="grid grid-cols-[13rem_1fr_3rem] items-center gap-3">
            <span className={`truncate font-mono text-[12.5px] ${c.pass ? "text-accent" : "text-fg-dim"}`} title={c.name}>
              {c.name}
            </span>
            <div className="relative h-4">
              <div className="absolute inset-y-[-4px] border-l border-dashed border-note" style={{ left: `${bar}%` }} />
              <div
                className={`bar-grow absolute top-1/2 h-4 -translate-y-1/2 ${c.pass ? "bg-accent" : "bg-fg-faint/70"}`}
                style={{
                  width: `${(Math.min(c.far, MAX_FAR) / MAX_FAR) * 100}%`,
                  transform: `translateY(-50%) scaleX(${inView ? 1 : 0})`,
                }}
              />
            </div>
            <span className="text-right font-mono text-[12.5px] text-fg-dim">{c.far.toFixed(1)}</span>
          </div>
        ))}
      </div>
    </figure>
  );
}

function ScanTable() {
  return (
    <div tabIndex={0} role="region" aria-label="Scan results table" className="mt-5 overflow-x-auto border border-line">
      <table className="w-full min-w-[44rem] border-collapse text-left">
        <thead>
          <tr className="border-b border-line bg-panel-2 font-mono text-[12.5px] text-fg-dim">
            <th scope="col" className="px-3 py-2.5 font-normal">check</th>
            <th scope="col" className="px-3 py-2.5 font-normal">flags / 100 PRs</th>
            <th scope="col" className="px-3 py-2.5 font-normal">undone [95% CI]</th>
            <th scope="col" className="px-3 py-2.5 font-normal">false alarms / 100 PRs</th>
            <th scope="col" className="px-3 py-2.5 font-normal">verdict</th>
          </tr>
        </thead>
        <tbody className="font-mono text-[13px]">
          {S.checks.map((c) => (
            <tr key={c.key} className={`border-b border-line last:border-0 ${c.pass ? "bg-accent/[0.05]" : ""}`}>
              <th scope="row" className="px-3 py-2.5 text-left font-normal text-fg">{c.name}</th>
              <td className="px-3 py-2.5 text-fg-dim">{c.flags_per_100.toFixed(1)}</td>
              <td className="px-3 py-2.5 text-fg-dim">
                {c.undone.toFixed(1)}% <span className="text-fg-faint">[{c.undone_lo.toFixed(1)}–{c.undone_hi.toFixed(1)}]</span>
              </td>
              <td className="px-3 py-2.5 text-fg-dim">{c.far.toFixed(1)}</td>
              <td className={`px-3 py-2.5 ${c.pass ? "font-bold text-accent" : "text-fg-faint"}`}>{c.pass ? "pass" : "fail"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function LlmTable() {
  return (
    <div className="mt-8">
      <h3 className="text-[17px] font-bold text-fg">Is an LLM reviewer better?</h3>
      <p className="mt-2 max-w-3xl text-[13px] leading-relaxed text-fg-dim">
        Claude Haiku (<code>{L.model}</code>) reviewed {L.prs} PRs from the same sample ({L.merged} merged),
        told the eight Trellis issue classes plus &ldquo;any other defect&rdquo;, and was scored by the
        same rules. It used about {L.tokens_per_pr.toLocaleString("en-US")} tokens and {L.seconds_per_pr} s
        per PR. On this subset {L.base_line_undone}% of added lines are undone anyway.
      </p>
      <div tabIndex={0} role="region" aria-label="LLM comparison table" className="mt-4 overflow-x-auto border border-line">
        <table className="w-full min-w-[40rem] border-collapse text-left">
          <thead>
            <tr className="border-b border-line bg-panel-2 font-mono text-[12.5px] text-fg-dim">
              <th scope="col" className="px-3 py-2.5 font-normal">reviewer</th>
              <th scope="col" className="px-3 py-2.5 font-normal">PRs flagged</th>
              <th scope="col" className="px-3 py-2.5 font-normal">flags / 100 PRs</th>
              <th scope="col" className="px-3 py-2.5 font-normal">undone</th>
              <th scope="col" className="px-3 py-2.5 font-normal">false alarms / 100 PRs</th>
            </tr>
          </thead>
          <tbody className="font-mono text-[13px]">
            {L.rows.map((r) => (
              <tr key={r.name} className={`border-b border-line last:border-0 ${r.ours ? "bg-accent/[0.05]" : ""}`}>
                <th scope="row" className={`px-3 py-2.5 text-left font-normal ${r.ours ? "text-accent" : "text-fg"}`}>{r.name}</th>
                <td className="px-3 py-2.5 text-fg-dim">{r.flagged_pct}%</td>
                <td className="px-3 py-2.5 text-fg-dim">{r.flags_per_100.toFixed(1)}</td>
                <td className="px-3 py-2.5 text-fg-dim">{r.undone.toFixed(1)}%</td>
                <td className="px-3 py-2.5 text-fg-dim">{r.far.toFixed(1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
