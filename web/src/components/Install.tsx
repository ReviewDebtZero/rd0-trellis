import data from "@/data/trellis.json";
import { ACTION_YAML, AIDEV, PAPERS, PIP_INSTALL, REPO, TOML } from "@/data/site";
import { CopyLine } from "./CopyLine";
import { Frame, Heading, Section } from "./ui";

export function Problem() {
  const a = data.audit;
  const stats = [
    { v: `${a.with_instruction_files} of ${a.reachable}`, k: "had an agent-instruction file" },
    { v: `${a.repos_with_unenforced_checkable_rule} of ${a.with_rules}`, k: "of those with rules had at least one checkable rule nothing enforced" },
    { v: "0", k: "LLM calls needed to find them" },
  ];
  return (
    <Section index="00" label="why this exists">
      <Heading lead="Prose is not enforcement." accent="Agents read the rule and break it anyway." />
      <p className="mt-4 max-w-2xl text-[15px] leading-relaxed text-fg-dim">
        We ran <code>trellis audit</code> on {a.sampled} randomly sampled, non-fork repositories from the
        public <a href={AIDEV} className="text-fg underline underline-offset-2 hover:text-accent">AIDev</a>{" "}
        dataset of agent PRs. Of the {a.reachable} we could read:
      </p>
      <div className="mt-6 grid gap-3 sm:grid-cols-3">
        {stats.map((s) => (
          <div key={s.k} className="border border-line bg-panel p-4">
            <p className="font-mono text-4xl font-bold tracking-tight text-note">{s.v}</p>
            <p className="mt-2 text-[13px] leading-relaxed text-fg-dim">{s.k}</p>
          </div>
        ))}
      </div>
      <p className="mt-4 max-w-3xl font-mono text-[12.5px] leading-relaxed text-fg-faint">
        The most common: keep PRs in scope, ban <code>any</code>, explain CI changes. &ldquo;Checkable&rdquo;
        is the audit&rsquo;s own pattern-based label; a blinded human check of those labels is under way and
        the counts may shrink.
      </p>
    </Section>
  );
}

export function Install() {
  return (
    <Section id="install" index="05" label="add it to your repo">
      <Heading lead="Start with zero config." accent="Add rules as reviews repeat." />

      <div className="mt-8 grid gap-5 lg:grid-cols-2">
        <div className="min-w-0">
          <p className="font-mono text-[12.5px] text-fg-dim">1 · as a GitHub Action</p>
          <p className="mt-2 text-[13px] leading-relaxed text-fg-dim">
            Drop this in <code className="text-fg">.github/workflows/trellis.yml</code>. Trellis posts one
            comment, edits it when the PR changes, and stays silent on clean PRs. It fails the check only
            when a rule set to <code className="text-fg">error</code> got worse.
          </p>
          <Frame className="mt-3" title=".github/workflows/trellis.yml">
            <pre tabIndex={0} role="region" aria-label="GitHub Action workflow" className="overflow-x-auto px-3 py-3 font-mono text-[12.5px] leading-relaxed text-fg-dim">
              {ACTION_YAML}
            </pre>
          </Frame>
          <p className="mt-3 text-[13px] leading-relaxed text-fg-faint">
            <code className="text-fg-dim">pull_request_target</code> is safe here: Trellis reads the diff
            and your <code className="text-fg-dim">trellis.toml</code> from the base branch through the
            GitHub API and never checks out or runs the PR&rsquo;s code.
          </p>
        </div>

        <div className="min-w-0">
          <p className="font-mono text-[12.5px] text-fg-dim">2 · or from the command line</p>
          <div className="mt-3 space-y-2">
            <CopyLine command={PIP_INSTALL} />
            <CopyLine command="trellis audit . --write trellis-config" />
            <CopyLine command="git diff origin/main | trellis scan -" />
            <CopyLine command="trellis check --base origin/main" />
          </div>
          <p className="mt-4 text-[13px] leading-relaxed text-fg-dim">
            <code className="text-fg">audit --write</code> saves the generated snippets to that folder.
            Merge them into your linter config and a <code className="text-fg">trellis.toml</code> at the
            repository root, which <code className="text-fg">scan</code> and{" "}
            <code className="text-fg">check</code> read. Each rule carries the fix, so an agent can act on it:
          </p>
          <Frame className="mt-3" title="trellis.toml">
            <pre tabIndex={0} role="region" aria-label="trellis.toml example" className="overflow-x-auto px-3 py-3 font-mono text-[12.5px] leading-relaxed text-fg-dim">
              {TOML}
            </pre>
          </Frame>
          <a
            href={PAPERS.guide}
            className="mt-4 inline-block border border-line px-3 py-1.5 font-mono text-[13px] text-fg-dim transition-colors hover:border-line-bright hover:text-fg"
          >
            User guide →
          </a>
        </div>
      </div>
    </Section>
  );
}

export function Limits() {
  return (
    <Section index="06" label="what it does not do">
      <Heading lead="The limits," accent="stated plainly." />
      <ul className="mt-6 grid gap-3 lg:grid-cols-4">
        {[
          {
            t: "Regex, not syntax",
            b: "Custom rules match text on added lines. Use ESLint, Ruff or ast-grep for anything that needs the syntax tree.",
          },
          {
            t: "The audit is pattern-based",
            b: "It knows about 35 rule shapes plus import bans and directory boundaries, and calls the rest a judgment call. It does not yet see rules turned on by presets such as typescript-eslint recommended, or by Biome and oxlint.",
          },
          {
            t: "Config is read repo-wide",
            b: "A lint rule enabled in any package counts as enforced for the whole repository; per-package coverage in monorepos is not modeled.",
          },
          {
            t: "Six of eight checks miss the bar",
            b: "They ship as warnings you can switch off. Only the two that passed our pre-set bar are worth gating on today.",
          },
        ].map((x) => (
          <li key={x.t} className="border border-line bg-panel p-4">
            <h3 className="font-mono text-[13px] text-note">{x.t}</h3>
            <p className="mt-2 text-[13px] leading-relaxed text-fg-dim">{x.b}</p>
          </li>
        ))}
      </ul>
    </Section>
  );
}

export function Research() {
  return (
    <Section id="research" index="07" label="the research">
      <Heading lead="Does a check behind a rule" accent="change what agents do?" />
      <p className="mt-4 max-w-3xl text-[15px] leading-relaxed text-fg-dim">
        Recent work asks what instruction files say and whether agents follow them. Our open question is
        different: on real agent PRs, is a rule that a linter enforces broken less often than one that
        exists only as prose? Trellis is the instrument. Everything below is a draft; every number links
        to the script and result file that produced it.
      </p>
      <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { t: "Tool demo paper", d: "Trellis Bench: testing anti-slop lint rules on real agent pull requests. FSE 2027 draft.", href: PAPERS.bench },
          { t: "Workshop paper", d: "Deterministic checks and an LLM reviewer on coding-agent PRs. Draft.", href: PAPERS.workshop },
          { t: "Scripts and results", d: "Scan replay, LLM baseline and repository audits, reproducible from AIDev.", href: PAPERS.research },
          { t: "Claims ledger", d: "Each number in the papers, its source file and its status.", href: PAPERS.claims },
        ].map((x) => (
          <a key={x.t} href={x.href} className="border border-line bg-panel p-4 transition-colors hover:border-accent/40">
            <p className="font-mono text-[13px] text-accent">{x.t} →</p>
            <p className="mt-2 text-[13px] leading-relaxed text-fg-dim">{x.d}</p>
          </a>
        ))}
      </div>
      <p className="mt-4 font-mono text-[12.5px] text-fg-faint">
        Source: <a href={REPO} className="hover:text-accent">{REPO.replace("https://", "")}</a>
      </p>
    </Section>
  );
}
