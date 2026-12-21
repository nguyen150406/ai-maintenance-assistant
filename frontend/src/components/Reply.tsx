"use client";

import { ArrowRight, Check, ChevronDown, CircleCheck, Minus, OctagonX, TriangleAlert, Wrench, X } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { Evidence, Marker, Sources, siteOf, withMarkers } from "@/components/Evidence";
import { DeviceTile } from "@/components/Appliance";
import { Dial } from "@/components/icons";
import { Button, Notice, Segments, btn } from "@/components/ui";
import type { AssistantReply, Schemas } from "@/lib/api";
import type { CaseStep, Outcome } from "@/lib/case";
import { DEGRADED_LABEL, HAZARD_LABEL, REASON_LABEL } from "@/lib/labels";

type Props = {
  reply: AssistantReply;
  anchor: string; // unique per turn, for citation links
  onChoice?: (id: string) => void; // only on the latest reply of an open session
  outcome?: Outcome; // how its step ended: a finished step folds to one line
  steps?: CaseStep[]; // all steps of the session, for the closing summary
  summaryHref?: string;
};

/** One assistant reply: finding, sources, the step to do now, or how the session ended.
 *  Safety warnings and citations are always shown when present (AMA-38 AC). */
export function Reply({ reply, anchor, onChoice, outcome = "current", steps = [], summaryHref }: Props) {
  const { kind, step, warnings, citations } = reply;
  // The step has its own panel, so its paragraph ("Bước 1: …") is left out of the text above it.
  const text = reply.message.split(/\n{2,}/).filter((p) => !(step && /^(Bước|Step) \d+\s*:/.test(p)));
  const choices = onChoice && reply.choices && reply.choices.length > 0 && <Choices items={reply.choices} onChoice={onChoice} />;
  const paragraphs = text.map((p, i) => (
    <p key={i} className="message">
      {withMarkers(p)}
    </p>
  ));
  const sources = <Sources citations={citations} />;

  return (
    <Evidence anchor={anchor} citations={citations}>
      <div className="reply">
        {reply.degraded.map((d) => (
          <Notice key={d}>{DEGRADED_LABEL[d]}</Notice>
        ))}

        {kind === "blocked" ? (
          <Critical message={reply.message} warnings={warnings} />
        ) : kind === "resolved" ? (
          <Resolved steps={steps} category={reply.slots.category_id}>{paragraphs}</Resolved>
        ) : kind === "escalated" ? (
          <section className="ending">
            <span className="ending-icon" aria-hidden>
              <Wrench size={26} strokeWidth={1.8} />
            </span>
            <div>
              <h2>Nên nhờ kỹ thuật viên</h2>
              {paragraphs}
            </div>
          </section>
        ) : (
          text.length > 0 && (
            <div className="finding">
              <span className="ama" aria-hidden>
                <Dial size={24} />
              </span>
              {step && <h2>Nhận định</h2>}
              {paragraphs}
              {sources}
            </div>
          )
        )}

        {step ? (
          <Step step={step} outcome={outcome} warnings={warnings} choices={choices} sources={text.length === 0 && sources} />
        ) : (
          <>
            {kind !== "blocked" && <Warnings items={warnings} />}
            {choices}
          </>
        )}

        {reply.escalation && <Handoff info={reply.escalation} tried={steps.length} href={summaryHref} />}
      </div>
    </Evidence>
  );
}

function Choices({ items, onChoice }: { items: Schemas["Choice"][]; onChoice: (id: string) => void }) {
  const icon = (id: string) =>
    id === "resolved" ? (
      <CircleCheck size={20} strokeWidth={2} aria-hidden />
    ) : id === "not_resolved" ? (
      <ArrowRight size={20} strokeWidth={2} aria-hidden />
    ) : id.startsWith("slot:category_id:") ? (
      <DeviceTile category={id.split(":")[2]} />
    ) : null;
  return (
    <div className="choices" role="group" aria-label="Trả lời nhanh">
      {items.map((c) => (
        <Button key={c.id} className={`choice ${c.id === "resolved" ? "yes" : c.id === "not_resolved" ? "no" : ""}`} onClick={() => onChoice(c.id)}>
          {icon(c.id)}
          {c.label}
        </Button>
      ))}
    </div>
  );
}

function Warnings({ items }: { items: Schemas["SafetyWarning"][] }) {
  if (items.length === 0) return null;
  return (
    <Notice tone="warn" role="alert">
      {items.map((w) => (
        <p key={w.rule_id}>
          <strong>{HAZARD_LABEL[w.hazard]}:</strong> {w.message}
        </p>
      ))}
    </Notice>
  );
}

const OUTCOME: Record<Exclude<Outcome, "current">, { label: string; icon: typeof CircleCheck }> = {
  resolved: { label: "Đã hết lỗi", icon: Check },
  not_resolved: { label: "Chưa hết lỗi", icon: X },
  open: { label: "Chưa có kết quả", icon: Minus },
};
/** The round marker of a step: its number while it is being done, then its result. */
export function StepIcon({ outcome, n }: { outcome: Outcome; n?: number }) {
  if (outcome === "current") return <span className="step-n current" aria-hidden>{n}</span>;
  const { icon: Icon } = OUTCOME[outcome];
  return (
    <span className={`step-n ${outcome}`} aria-hidden>
      <Icon size={16} strokeWidth={2.4} />
    </span>
  );
}
export const outcomeLabel = (o: Outcome) => (o === "current" ? "Đang làm" : OUTCOME[o].label);

type StepProps = { step: Schemas["Step"]; outcome: Outcome; warnings: Schemas["SafetyWarning"][]; choices: ReactNode; sources: ReactNode };

/** The step to do now is one panel: where we are, what to watch out for, what to do, how it went.
 *  A finished step folds to a line with its result and opens again on request. */
function Step({ step, outcome, warnings, choices, sources }: StepProps) {
  const body = (
    <>
      <Warnings items={warnings} />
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
      <details className="fold">
        <summary>
          <StepIcon outcome={outcome} n={step.index} />
          <span className="fold-text">
            <strong>Bước {step.index}</strong> {step.text}
          </span>
          {warnings.length > 0 && <TriangleAlert size={16} className="warn" aria-label="Có cảnh báo an toàn" />}
          <span className="fold-end">{outcomeLabel(outcome)}</span>
          <ChevronDown size={16} className="chevron" aria-hidden />
        </summary>
        <div className="fold-body">
          {body}
          {sources}
        </div>
      </details>
    );
  }
  return (
    <section className="step">
      <StepIcon outcome="current" n={step.index} />
      <header>
        <h2>
          Bước {step.index}
          {step.total ? `/${step.total}` : ""}
        </h2>
        {step.total && step.total > 1 && <Segments total={step.total} at={step.index} />}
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
  const actions = message.split(/(?<=[.!])\s+/).filter(Boolean);
  return (
    <section className="critical" role="alert">
      <span className="ending-icon" aria-hidden>
        <OctagonX size={30} strokeWidth={2} />
      </span>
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
      </div>
    </section>
  );
}

function Resolved({ steps, category, children }: { steps: CaseStep[]; category?: string | null; children: ReactNode }) {
  const worked = steps.findLast((s) => s.outcome === "resolved");
  return (
    <section className="ending ok">
      <span className="fixed" aria-hidden>
        <DeviceTile category={category} />
        <Check size={22} strokeWidth={3} />
      </span>
      <div>
        <h2>Đã khắc phục</h2>
        {children}
        {worked && (
          <p className="worked">
            <strong>Hết lỗi sau bước {worked.index}:</strong> {worked.text}
          </p>
        )}
      </div>
    </section>
  );
}

function Handoff({ info, tried, href }: { info: Schemas["EscalationInfo"]; tried: number; href?: string }) {
  return (
    <section className="handoff">
      <dl className="facts">
        <dt>Lý do</dt>
        <dd>{REASON_LABEL[info.reason]}</dd>
        {tried > 0 && (
          <>
            <dt>Đã thử</dt>
            <dd>{tried} bước</dd>
          </>
        )}
        <Support support={info.support} />
      </dl>
      {href && (
        <Link href={href} className={btn("primary")}>
          Xem tóm tắt cho kỹ thuật viên
        </Link>
      )}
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
