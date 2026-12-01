import { AUDIT_OUTPUT, CHECK_OUTPUT, REPO, SCAN_OUTPUT } from "@/data/site";
import { Frame, Heading, Section } from "./ui";

function Out({ label, text }: { label: string; text: string }) {
  return (
    <pre tabIndex={0} role="region" aria-label={label} className="overflow-x-auto px-3 py-3 font-mono text-[12px] leading-relaxed text-fg-dim">
      {text}
    </pre>
  );
}

export function Demo() {
  const ex = `${REPO}/tree/main/packages/rd0-trellis/examples`;
  return (
    <Section id="demo" index="01" label="what it looks like">
      <Heading lead="Three commands." accent="Each finding names the fix." />
      <p className="mt-4 max-w-2xl text-[15px] leading-relaxed text-fg-dim">
        Real output on the example repository and agent PR that ship with the package. The agent that
        opened the PR can act on every finding without a human rewriting it.
      </p>
      <div className="mt-8 grid gap-5">
        <Frame title="1 · audit the instruction files" right={<a href={ex} className="hover:text-accent">examples →</a>}>
          <Out label="trellis audit output" text={AUDIT_OUTPUT} />
        </Frame>
        <div className="grid min-w-0 gap-5 lg:grid-cols-[1.6fr_1fr]">
          <Frame title="2 · scan an agent PR">
            <Out label="trellis scan output" text={SCAN_OUTPUT} />
          </Frame>
          <Frame title="3 · ratchet: fail only on new debt">
            <Out label="trellis check output" text={CHECK_OUTPUT} />
          </Frame>
        </div>
      </div>
    </Section>
  );
}
