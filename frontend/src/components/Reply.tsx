"use client";

import { ExternalLink, OctagonAlert, PhoneCall, TriangleAlert } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { DeviceIcon } from "@/components/icons";
import type { AssistantReply, Schemas } from "@/lib/api";
import { DEGRADED_LABEL, HAZARD_LABEL, REASON_LABEL, SOURCE_LABEL, TRUST_LABEL } from "@/lib/labels";

type Props = {
  reply: AssistantReply;
  anchor: string; // unique per turn, for citation links
  onChoice?: (id: string) => void; // only on the latest reply of an open session
  summaryHref?: string;
};
type Cite = (id: string) => string;

/** One assistant reply. Safety warnings and citations are always shown when present (AMA-38 AC). */
export function Reply({ reply, anchor, onChoice, summaryHref }: Props) {
  const cite: Cite = (id) => `${anchor}-${id}`;
  // The step has its own card, so its paragraph ("Bước 1: …") is left out of the text above it.
  const text = reply.message.split(/\n{2,}/).filter((p) => !(reply.step && /^(Bước|Step) \d+\s*:/.test(p)));
  const blocked = reply.kind === "blocked";
  return (
    <div className="reply">
      {reply.degraded.map((d) => (
        <p key={d} className="notice">
          {DEGRADED_LABEL[d]}
        </p>
      ))}
      {blocked && (
        <div className="callout danger">
          <OctagonAlert size={22} aria-hidden />
          <div>
            <strong>Dừng lại, tình huống này nguy hiểm</strong>
            <Paragraphs text={text} cite={cite} />
          </div>
        </div>
      )}
      {reply.warnings.length > 0 && (
        <div role="alert" className="callout warn">
          <TriangleAlert size={20} aria-hidden />
          <div>
            {reply.warnings.map((w) => (
              <p key={w.rule_id}>
                <strong>{HAZARD_LABEL[w.hazard]}:</strong> {w.message}
              </p>
            ))}
          </div>
        </div>
      )}
      {!blocked && <Paragraphs text={text} cite={cite} />}
      {reply.step && <Step step={reply.step} cite={cite} />}

      {reply.escalation && (
        <div className="handoff">
          <PhoneCall size={20} aria-hidden />
          <div>
            <p>
              <span className="muted">Lý do:</span> <strong>{REASON_LABEL[reply.escalation.reason]}</strong>
            </p>
            <Support support={reply.escalation.support} />
            {summaryHref && (
              <Link href={summaryHref} className="button">
                Xem tóm tắt cho kỹ thuật viên
              </Link>
            )}
          </div>
        </div>
      )}

      {reply.citations.length > 0 && (
        <section className="sources" aria-label="Nguồn tham khảo">
          <ol>
            {reply.citations.map((c) => (
              <Citation key={c.citation_id} c={c} id={cite(c.citation_id)} />
            ))}
          </ol>
        </section>
      )}

      {onChoice && reply.choices && reply.choices.length > 0 && (
        <div className="choices">
          {reply.choices.map((c) => (
            <button
              key={c.id}
              type="button"
              className={c.id === "resolved" ? "choice positive" : "choice"}
              onClick={() => onChoice(c.id)}
            >
              {c.id.startsWith("slot:category_id:") && <DeviceIcon category={c.id.split(":")[2]} />}
              {c.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function Paragraphs({ text, cite }: { text: string[]; cite: Cite }) {
  return text.map((p, i) => (
    <p key={i} className="message">
      {withMarkers(p, cite)}
    </p>
  ));
}

function Step({ step, cite }: { step: Schemas["Step"]; cite: Cite }) {
  const total = step.total ?? step.index;
  return (
    <div className="step">
      <div className="step-head">
        <span className="step-count">
          Bước {step.index}
          {step.total ? `/${step.total}` : ""}
        </span>
        <span className="pips" aria-hidden>
          {Array.from({ length: total }, (_, i) => (
            <i key={i} className={i < step.index ? "on" : ""} />
          ))}
        </span>
        {step.safety_level === "caution" && <span className="badge caution">Cẩn thận</span>}
      </div>
      <p className="step-text">
        {step.text} {step.citation_ids.map((id) => marker(id, cite))}
      </p>
      {step.precautions && step.precautions.length > 0 && (
        <ul className="precautions">
          {step.precautions.map((p) => (
            <li key={p}>{p}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Citation({ c, id }: { c: Schemas["Citation"]; id: string }) {
  const where = [c.heading_path?.at(-1), c.page ? `trang ${c.page}` : null].filter(Boolean).join(", ");
  const n = c.citation_id.slice(1);
  return (
    <li id={id}>
      <span className="source-n" aria-hidden>
        {n}
      </span>
      <div>
        {c.url ? (
          <a href={c.url} target="_blank" rel="noreferrer noopener">
            {c.title}
            <ExternalLink size={13} aria-hidden />
          </a>
        ) : (
          <span>{c.title}</span>
        )}
        <small>
          {SOURCE_LABEL[c.source_type]} · {TRUST_LABEL[c.trust_level]}
          {where && ` · ${where}`}
        </small>
        {c.excerpt && <small className="excerpt">“{c.excerpt}”</small>}
        {c.attribution && <small>{c.attribution}</small>}
      </div>
    </li>
  );
}

export function Support({ support }: { support?: Schemas["BrandSupport"] }) {
  if (!support || (!support.url && !support.hotline)) return null;
  return (
    <p className="support">
      <span className="muted">Hỗ trợ chính hãng:</span>{" "}
      {support.hotline && <a href={`tel:${support.hotline}`}>{support.hotline}</a>}
      {support.hotline && support.url && " · "}
      {support.url && (
        <a href={support.url} target="_blank" rel="noreferrer noopener">
          {new URL(support.url).hostname.replace(/^www\./, "")}
        </a>
      )}
    </p>
  );
}

function marker(id: string, cite: Cite): ReactNode {
  return (
    <a key={id} className="mark" href={`#${cite(id)}`} aria-label={`nguồn ${id.slice(1)}`}>
      {id.slice(1)}
    </a>
  );
}

/** "[c1]" markers in the text become links to the matching citation. */
function withMarkers(text: string, cite: Cite): ReactNode[] {
  return text.split(/\s*\[(c\d+)\]/).map((part, i) => (i % 2 === 1 ? marker(part, cite) : part));
}
