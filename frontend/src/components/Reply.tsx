"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import type { AssistantReply, Schemas } from "@/lib/api";
import { DEGRADED_LABEL, HAZARD_LABEL, REASON_LABEL, SOURCE_LABEL, TRUST_LABEL } from "@/lib/labels";

type Props = {
  reply: AssistantReply;
  anchor: string; // unique per turn, for citation links
  onChoice?: (id: string) => void; // only on the latest reply of an open session
  summaryHref?: string;
};

/** One assistant reply. Safety warnings and citations are always shown when present (AMA-38 AC). */
export function Reply({ reply, anchor, onChoice, summaryHref }: Props) {
  const cite = (id: string) => `${anchor}-${id}`;
  return (
    <div className={`reply reply-${reply.kind}`}>
      {reply.degraded.map((d) => (
        <p key={d} className="notice">
          {DEGRADED_LABEL[d]}
        </p>
      ))}
      {reply.warnings.length > 0 && (
        <div role="alert" className="warnings">
          {reply.warnings.map((w) => (
            <p key={w.rule_id}>
              <strong>⚠ {HAZARD_LABEL[w.hazard]}:</strong> {w.message}
            </p>
          ))}
        </div>
      )}

      {reply.step ? (
        <Step step={reply.step} message={reply.message} cite={cite} />
      ) : (
        <p className="message">{withMarkers(reply.message, cite)}</p>
      )}

      {reply.escalation && (
        <div className="escalation">
          <p>
            <strong>Lý do:</strong> {REASON_LABEL[reply.escalation.reason]}
          </p>
          <Support support={reply.escalation.support} />
          {summaryHref && <Link href={summaryHref}>Xem tóm tắt cho kỹ thuật viên</Link>}
        </div>
      )}

      {onChoice && reply.choices && reply.choices.length > 0 && (
        <div className="choices">
          {reply.choices.map((c) => (
            <button key={c.id} type="button" onClick={() => onChoice(c.id)}>
              {c.label}
            </button>
          ))}
        </div>
      )}

      {reply.citations.length > 0 && (
        <details className="citations" open>
          <summary>Nguồn tham khảo ({reply.citations.length})</summary>
          <ol>
            {reply.citations.map((c) => (
              <Citation key={c.citation_id} c={c} id={cite(c.citation_id)} />
            ))}
          </ol>
        </details>
      )}
    </div>
  );
}

function Step({ step, message, cite }: { step: Schemas["Step"]; message: string; cite: (id: string) => string }) {
  return (
    <div className="step">
      <p className="step-head">
        Bước {step.index}
        {step.total ? `/${step.total}` : ""}
        {step.safety_level === "caution" && <span className="badge caution">Cẩn thận</span>}
      </p>
      {step.precautions && step.precautions.length > 0 && (
        <ul className="precautions">
          {step.precautions.map((p) => (
            <li key={p}>{p}</li>
          ))}
        </ul>
      )}
      <p className="message">{withMarkers(message, cite)}</p>
    </div>
  );
}

function Citation({ c, id }: { c: Schemas["Citation"]; id: string }) {
  const where = [c.heading_path?.join(" › "), c.page ? `trang ${c.page}` : null].filter(Boolean).join(", ");
  return (
    <li id={id}>
      {c.url ? (
        <a href={c.url} target="_blank" rel="noreferrer noopener">
          {c.title}
        </a>
      ) : (
        c.title
      )}
      {where && <span className="muted"> · {where}</span>}
      <span className="muted">
        {" "}
        · {SOURCE_LABEL[c.source_type]}, {TRUST_LABEL[c.trust_level]}
      </span>
      {c.excerpt && <blockquote>{c.excerpt}</blockquote>}
      {c.attribution && <small className="muted">{c.attribution}</small>}
    </li>
  );
}

export function Support({ support }: { support?: Schemas["BrandSupport"] }) {
  if (!support || (!support.url && !support.hotline)) return null;
  return (
    <p>
      Hỗ trợ chính hãng:{" "}
      {support.hotline && <a href={`tel:${support.hotline}`}>{support.hotline}</a>}
      {support.hotline && support.url && " · "}
      {support.url && (
        <a href={support.url} target="_blank" rel="noreferrer noopener">
          {support.url}
        </a>
      )}
    </p>
  );
}

/** "[c1]" markers in the text become links to the matching citation. */
function withMarkers(text: string, cite: (id: string) => string): ReactNode[] {
  return text.split(/\[(c\d+)\]/).map((part, i) =>
    i % 2 === 1 ? (
      <sup key={i}>
        <a href={`#${cite(part)}`} aria-label={`nguồn ${part.slice(1)}`}>
          [{part.slice(1)}]
        </a>
      </sup>
    ) : (
      part
    ),
  );
}
