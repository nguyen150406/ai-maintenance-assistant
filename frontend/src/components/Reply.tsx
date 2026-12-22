"use client";

import { ChevronDown, CircleCheck, CircleMinus, OctagonX, Phone } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { ReadAloud } from "@/components/ReadAloud";
import { Evidence, Marker, Sources, siteOf, withMarkers } from "@/components/Evidence";
import { DeviceIcon } from "@/components/icons";
import { Button, Notice, btn } from "@/components/ui";
import type { AssistantReply, Schemas } from "@/lib/api";
import type { CaseStep, Outcome } from "@/lib/case";
import { DEGRADED_LABEL, HAZARD_LABEL, REASON_LABEL } from "@/lib/labels";

type Props = {
  reply: AssistantReply;
  anchor: string; // unique per turn, for citation links
  onChoice?: (id: string) => void; // only on the latest reply of an open session
  replaced?: boolean; // its step belongs to a plan that a later answer took the place of
  keep?: Schemas["SafetyWarning"][]; // warnings of a finished step that nothing after it repeats
  carry?: Schemas["SafetyWarning"][]; // warnings of earlier steps that still hold while this one is done
  first?: boolean; // the first finding of the session gets the heading; an answer to a later question does not
  outcome?: Outcome; // how its step ended: a finished step folds to one line
  steps?: CaseStep[]; // all steps of the session, for the closing summary
  summaryHref?: string;
};

/** One assistant reply: finding, sources, the step to do now, or how the session ended.
 *  Safety warnings and citations are always shown when present (AMA-38 AC). */
export function Reply({ reply, anchor, onChoice, first = true, replaced = false, keep = [], carry = [], outcome = "current", steps = [], summaryHref }: Props) {
  const { kind, step, warnings, citations } = reply;
  // The step has its own panel, so its paragraph ("Bước 1: …") is left out of the text above it.
  const text = reply.message.split(/\n{2,}/).filter((p) => !(step && /^(Bước|Step) \d+\s*:/.test(p)));
  // Before the last step "not yet" is the usual answer, and "fixed" the last thing to press by mistake.
  const likely = step?.total && step.index < step.total ? "not_resolved" : "resolved";
  const choices = onChoice && reply.choices && reply.choices.length > 0 && <Choices items={reply.choices} likely={likely} onChoice={onChoice} />;
  const paragraphs = text.map((p, i) => (
    <p key={i} className="message">
      {withMarkers(p)}
    </p>
  ));
  const inStep = step && outcome === "current"; // the step to do now comes before the list of its sources
  const sources = <Sources citations={citations} />;
  const handoff = reply.escalation && <Handoff info={reply.escalation} href={summaryHref} stopped={kind === "blocked"} />;

  return (
    <Evidence anchor={anchor} citations={citations}>
      <div className="reply">
        {reply.degraded.map((d) => (
          <Notice key={d}>{DEGRADED_LABEL[d]}</Notice>
        ))}

        {kind === "blocked" ? (
          <Critical message={reply.message} warnings={warnings} />
        ) : kind === "resolved" ? (
          <Resolved steps={steps}>{paragraphs}</Resolved>
        ) : kind === "escalated" ? (
          <section className="ending">
            <h2>Nên nhờ kỹ thuật viên</h2>
            {paragraphs}
            {handoff}
          </section>
        ) : (
          text.length > 0 && (
            <div className="finding">
              {step && first && <h2>Nhận định</h2>}
              {paragraphs}
              {!inStep && sources}
            </div>
          )
        )}

        {step ? (
          <Step step={step} replaced={replaced} keep={keep} carry={carry} outcome={outcome} warnings={warnings} choices={choices} sources={(inStep || text.length === 0) && sources} />
        ) : (
          <>
            {kind !== "blocked" && <Warnings items={warnings} />}
            {choices}
          </>
        )}

        {kind !== "escalated" && handoff}
      </div>
    </Evidence>
  );
}

function Choices({ items, likely, onChoice }: { items: Schemas["Choice"][]; likely: string; onChoice: (id: string) => void }) {
  return (
    <div className="choices" role="group" aria-label="Trả lời nhanh">
      {items.toSorted((a, b) => Number(b.id === likely) - Number(a.id === likely)).map((c) => (
        <Button key={c.id} variant={c.id === likely ? "primary" : "secondary"} className="choice" onClick={() => onChoice(c.id)}>
          {c.id.startsWith("slot:category_id:") && <DeviceIcon category={c.id.split(":")[2]} />}
          {c.label}
        </Button>
      ))}
    </div>
  );
}

/** `quiet`: said before, still true. `earlier`: from a step before this one. */
function Warnings({ items, quiet, earlier }: { items: Schemas["SafetyWarning"][]; quiet?: boolean; earlier?: boolean }) {
  if (items.length === 0) return null;
  return (
    <Notice tone="warn" role={quiet || earlier ? undefined : "alert"}>
      {earlier && <small>Đã nhắc ở bước trước</small>}
      {items.map((w) => (
        <p key={w.rule_id}>
          <strong>{HAZARD_LABEL[w.hazard]}:</strong> {w.message}
        </p>
      ))}
    </Notice>
  );
}

const OUTCOME: Record<Exclude<Outcome, "current">, { label: string; icon: typeof CircleCheck }> = {
  resolved: { label: "Đã hết lỗi", icon: CircleCheck },
  not_resolved: { label: "Đã làm, chưa hết lỗi", icon: CircleCheck },
  open: { label: "Chưa có kết quả", icon: CircleMinus },
};
/** How a step ended, as a round mark; a ring while it is being done. */
export function StepIcon({ outcome }: { outcome: Outcome }) {
  const Icon = outcome === "current" ? null : OUTCOME[outcome].icon;
  return (
    <span className={`step-mark ${outcome}`} aria-hidden>
      {Icon && <Icon />}
    </span>
  );
}
export const outcomeLabel = (o: Outcome) => (o === "current" ? "Đang làm" : OUTCOME[o].label);

type StepProps = { step: Schemas["Step"]; replaced: boolean; keep: Schemas["SafetyWarning"][]; carry: Schemas["SafetyWarning"][]; outcome: Outcome; warnings: Schemas["SafetyWarning"][]; choices: ReactNode; sources: ReactNode };

/** The step to do now is one panel: where we are, what to watch out for, what to do, how it went.
 *  A finished step folds to a line with its result and opens again on request. */
function Step({ step, replaced, keep, carry, outcome, warnings, choices, sources }: StepProps) {
  const body = (
    <>
      <Warnings items={carry} earlier />
      <Warnings items={outcome === "current" ? warnings : warnings.filter((w) => !keep.includes(w))} />
      <p className="step-text">
        {step.text} {step.citation_ids.map((id) => <Marker key={id} id={id} />)}
      </p>
      {step.precautions && step.precautions.length > 0 && (
        <ul className="precautions">
          {step.precautions.map((p) => (
            <li key={p}>{p}</li>
          ))}
        </ul>
      )}
    </>
  );
  if (outcome !== "current") {
    return (
      <div className="fold">
        <details>
          <summary>
            <StepIcon outcome={outcome} />
            <span className="fold-text">
              {/* a new plan counts from 1 again, so the numbers of the old one would contradict it */}
              <strong>{replaced ? "Trước đó" : `Bước ${step.index}`}</strong> {step.text}
            </span>
            <span className="fold-end">{replaced && outcome === "open" ? "Đã đổi hướng dẫn" : outcomeLabel(outcome)}</span>
            <ChevronDown className="chevron" aria-hidden />
          </summary>
          <div className="fold-body">
            {body}
            {sources}
          </div>
        </details>
        {keep.length > 0 && (
          <div className="fold-warn">
            <Warnings items={keep} quiet />
          </div>
        )}
      </div>
    );
  }
  return (
    <section className="step">
      <header>
        <h2>
          Bước {step.index}
          {step.total ? `/${step.total}` : ""}
        </h2>
        <ReadAloud text={[...[...carry, ...warnings].map((w) => `Chú ý: ${w.message}`), step.text, ...(step.precautions ?? [])].join(". ")} />
      </header>
      {body}
      {choices && (
        <footer>
          <p>Làm xong bước này, máy thế nào?</p>
          {choices}
        </footer>
      )}
      {sources}
    </section>
  );
}

/** Safety stop: the first thing seen on the page, one action per line, no motion. The words are the Safety Gate's. */
function Critical({ message, warnings }: { message: string; warnings: Schemas["SafetyWarning"][] }) {
  const numbers = [...new Set([...message.matchAll(/(?:gọi|call)\s+(\d{3})\b/gi)].map((m) => m[1]))]; // only numbers the gate names
  const actions = message.split(/(?<=[.!])\s+/).filter(Boolean);
  return (
    <section className="critical" role="alert">
      <OctagonX aria-hidden />
      <div>
        <h2>Dừng lại, tình huống này nguy hiểm</h2>
        {warnings.map((w) => (
          <p key={w.rule_id}>
            {HAZARD_LABEL[w.hazard]}: {w.message}
          </p>
        ))}
        <ul>
          {actions.map((a) => (
            <li key={a}>{a}</li>
          ))}
        </ul>
        {numbers.length > 0 && (
          <p className="calls">
            {numbers.map((n) => (
              <a key={n} href={`tel:${n}`} className={btn()}>
                <Phone aria-hidden /> Gọi {n}
              </a>
            ))}
          </p>
        )}
      </div>
    </section>
  );
}

function Resolved({ steps, children }: { steps: CaseStep[]; children: ReactNode }) {
  const worked = steps.findLast((s) => s.outcome === "resolved");
  return (
    <section className="ending ok">
      <h2>
        <CircleCheck aria-hidden /> Đã khắc phục
      </h2>
      {children}
      {worked && (
        <p className="worked">
          <strong>Hết lỗi sau bước {worked.index}:</strong> {worked.text}
        </p>
      )}
    </section>
  );
}

/** `stopped`: the safety stop above has said why. */
function Handoff({ info, href, stopped }: { info: Schemas["EscalationInfo"]; href?: string; stopped: boolean }) {
  return (
    <section className="handoff">
      {(!stopped || info.support?.url) && (
        <dl className="facts">
          {!stopped && (
            <>
              <dt>Lý do</dt>
              <dd>{REASON_LABEL[info.reason]}</dd>
            </>
          )}
          <Support support={{ ...info.support, hotline: undefined }} />
        </dl>
      )}
      <div className="actions">
        {href && (
          <Link href={href} className={btn(stopped ? "secondary" : "primary")}>
            Xem tóm tắt cho kỹ thuật viên
          </Link>
        )}
        {info.support?.hotline && (
          <a href={`tel:${info.support.hotline}`} className={btn()}>
            <Phone aria-hidden /> Gọi {info.support.hotline}
          </a>
        )}
      </div>
    </section>
  );
}

/** Rows for a .facts list. */
export function Support({ support }: { support?: Schemas["BrandSupport"] }) {
  if (!support || (!support.url && !support.hotline)) return null;
  return (
    <>
      <dt>Hỗ trợ chính hãng</dt>
      <dd>
        {support.hotline && <a href={`tel:${support.hotline}`}>{support.hotline}</a>}
        {support.hotline && support.url && " · "}
        {support.url && (
          <a href={support.url} target="_blank" rel="noreferrer noopener">
            {siteOf(support.url)}
          </a>
        )}
      </dd>
    </>
  );
}
