import data from "@/data/trellis.json";
import { AIDEV, PAPERS } from "@/data/site";
import { Heading, Section } from "./ui";

const B = data.lintbench;

export function LintBench() {
  return (
    <Section id="lint-packs" index="03" label="trellis bench: do anti-slop lint packs catch anything?">
      <Heading lead="No anti-slop pack beats" accent="stock ESLint." />
      <p className="mt-4 max-w-3xl text-[15px] leading-relaxed text-fg-dim">
        <code>trellis bench</code> runs any ESLint, Oxlint, Ruff or slopgate setup on real agent PRs from{" "}
        <a href={AIDEV} className="text-fg underline underline-offset-2 hover:text-accent">AIDev</a> and asks
        whether the lines it flags are undone later in the same PR more often than PR size alone predicts.
        That ratio is <span className="text-fg">O/E</span>: 1.0 means the flags carry no information. In a{" "}
        <a href={PAPERS.prereg} className="text-fg underline underline-offset-2 hover:text-accent">pre-registered</a>{" "}
        run on {B.prs.toLocaleString("en-US")} PRs, a pack passed only with O/E of at least 1.5, an interval above
        1.0, and at most 3 false alarms per 100 PRs. None did.
      </p>
      <div className="mt-6 grid gap-5 lg:grid-cols-2">
        {B.languages.map((L) => (
          <div key={L.lang} tabIndex={0} role="region" aria-label={`${L.lang} lint packs`} className="overflow-x-auto border border-line">
            <p className="border-b border-line bg-panel-2 px-3 py-2 font-mono text-[12.5px] text-fg-dim">
              {L.lang} · {L.prs.toLocaleString("en-US")} PRs
            </p>
            <table className="w-full min-w-[26rem] border-collapse text-left">
              <thead>
                <tr className="border-b border-line font-mono text-[12.5px] text-fg-faint">
                  <th scope="col" className="px-3 py-2 font-normal">pack</th>
                  <th scope="col" className="px-3 py-2 font-normal">O/E [95% CI]</th>
                  <th scope="col" className="px-3 py-2 font-normal">false alarms / 100 PRs</th>
                </tr>
              </thead>
              <tbody className="font-mono text-[13px]">
                {L.packs.map((p) => (
                  <tr key={p.id} className={`border-b border-line last:border-0 ${p.kind === "stock" ? "bg-accent/[0.05]" : ""}`}>
                    <th scope="row" className={`px-3 py-2 text-left font-normal ${p.kind === "stock" ? "text-accent" : "text-fg"}`}>
                      {p.name}
                      {p.kind !== "anti-slop" && <span className="text-fg-faint"> · baseline</span>}
                    </th>
                    <td className="whitespace-nowrap px-3 py-2 text-fg-dim">
                      {p.oe.toFixed(2)} <span className="text-fg-faint">[{p.lo.toFixed(2)}, {p.hi.toFixed(2)}]</span>
                    </td>
                    <td className="px-3 py-2 text-fg-dim">{p.far.toFixed(1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      </div>
      <p className="mt-6 max-w-3xl border-l-2 border-note/50 bg-note/[0.04] px-4 py-3 text-[13px] leading-relaxed text-fg-dim">
        <span className="font-mono text-note">honest note · </span>
        Trellis&rsquo;s own line checks score at chance too. &ldquo;Undone&rdquo; is a proxy for what a reviewer, CI or the
        agent changed, and each file is linted alone, so type-aware rules are off for every pack. slopgate ran on half
        the PRs and is in the write-up.{" "}
        <a href={PAPERS.lintslop} className="text-fg underline underline-offset-2 hover:text-accent">Results and scripts →</a>{" "}
        <a href={PAPERS.benchvideo} className="text-fg underline underline-offset-2 hover:text-accent">Screencast →</a>
      </p>
    </Section>
  );
}
