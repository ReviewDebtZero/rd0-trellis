import { Heading, Section } from "./ui";

const STEPS = [
  {
    id: "audit",
    title: "Read the rules",
    body: "Splits AGENTS.md, CLAUDE.md, Cursor and Copilot rules into statements and matches each against about 35 rule shapes, plus import bans and directory boundaries. Anything else is a judgment call and stays prose.",
  },
  {
    id: "audit",
    title: "Find what nothing enforces",
    body: "Reads the repository's ESLint, Ruff, import-linter and trellis.toml config, and reports which checkable rules already have a check. For the rest it writes the config to paste in.",
  },
  {
    id: "scan",
    title: "Catch slop with no config",
    body: "Reads only the added lines of a diff and flags new summary documents, lockfiles without a manifest change, suppressions with no reason, workaround comments and commented-out code.",
  },
  {
    id: "check",
    title: "Ratchet, never block old debt",
    body: "Counts each rule's hits on removed and added lines. A rule set to error fails the PR only when its count goes up, so moving code is not new debt and old debt does not block anyone.",
  },
];

export function HowItWorks() {
  return (
    <Section id="how" index="03" label="how it works">
      <Heading lead="Patterns and counts." accent="No LLM anywhere in the loop." />
      <p className="mt-4 max-w-2xl text-[15px] leading-relaxed text-fg-dim">
        Trellis prefers the linter you already run: when ESLint or Ruff has a rule for it, Trellis writes
        that rule. Its own regex rules cover the house rules no linter knows about.
      </p>
      <div tabIndex={0} role="region" aria-label="Pipeline diagram" className="mt-8 overflow-x-auto border border-line bg-panel">
        <pre className="px-5 py-4 font-mono text-[12.5px] leading-relaxed text-fg-dim">
{`  AGENTS.md ───▶ audit ──▶ enforced · enforceable · judgment ──▶ eslint / ruff / import-linter / trellis.toml
                                                                         │
  PR diff ─────▶ scan ───▶ findings, each with a fix  ◀──────────────────┘
                   │
  base branch ─▶ check ──▶ count before → after; fail only if an error rule went up`}
        </pre>
      </div>
      <ol className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {STEPS.map((s, i) => (
          <li key={s.title} className="border border-line bg-panel p-4">
            <p className="font-mono text-[12.5px] text-accent">{`s.0${i + 1} · ${s.id}`}</p>
            <h3 className="mt-2 text-[15px] font-bold text-fg">{s.title}</h3>
            <p className="mt-1.5 text-[13px] leading-relaxed text-fg-dim">{s.body}</p>
          </li>
        ))}
      </ol>
    </Section>
  );
}
