"use client";

import { ExternalLink } from "lucide-react";
import { createContext, useContext, useEffect, useRef, useState, type MouseEvent, type ReactNode } from "react";
import type { Schemas } from "@/lib/api";
import { SOURCE_LABEL, TRUST_LABEL } from "@/lib/labels";

type Citation = Schemas["Citation"];
type Value = { anchor: string; open: (id: string, e: MouseEvent<HTMLAnchorElement>) => void };
const EvidenceContext = createContext<Value>({ anchor: "", open: () => {} });

/** "https://www.lg.com/vn/…" → "lg.com"; an address we cannot read is shown as it is. */
export const siteOf = (url: string) => (URL.canParse(url) ? new URL(url).hostname.replace(/^www\./, "") : url);
const where = (c: Citation) => [...(c.heading_path ?? []).slice(-1), c.page ? `trang ${c.page}` : null].filter(Boolean).join(", ");

/** Gives the markers inside `children` their sources. A marker opens the source next to the text, so the reader keeps
 *  their place; without popover support it stays a link to the entry in the source list. */
export function Evidence({ anchor, citations, children }: { anchor: string; citations: Citation[]; children: ReactNode }) {
  const pop = useRef<HTMLDivElement>(null);
  const [shown, setShown] = useState<Citation | null>(null);
  useEffect(() => {
    const hide = () => pop.current?.hidePopover?.();
    window.addEventListener("scroll", hide, { passive: true, capture: true }); // the page scrolls inside the app frame
    return () => window.removeEventListener("scroll", hide, { capture: true });
  }, []);

  function open(id: string, e: MouseEvent<HTMLAnchorElement>) {
    const c = citations.find((x) => x.citation_id === id);
    const el = pop.current;
    if (!c || !el?.showPopover) return;
    e.preventDefault();
    setShown(c);
    const r = e.currentTarget.getBoundingClientRect();
    const below = innerHeight - r.bottom > 260; // else above the whole sentence, so that both can be read
    const over = below ? r : (e.currentTarget.closest("p") ?? e.currentTarget).getBoundingClientRect();
    el.style.setProperty("--x", `${Math.max(12, Math.min(r.left - 20, innerWidth - 364))}px`);
    el.style.setProperty("--top", below ? `${r.bottom + 8}px` : "auto");
    el.style.setProperty("--bottom", below ? "auto" : `${innerHeight - over.top + 8}px`);
    // `source` puts the card next in the Tab order; TypeScript does not know the argument yet
    (el as unknown as { showPopover(o: { source: Element }): void }).showPopover({ source: e.currentTarget });
  }
  return (
    <EvidenceContext.Provider value={{ anchor, open }}>
      {children}
      {citations.length > 0 && (
        <div ref={pop} popover="auto" className="source-card">
          {shown && (
            <>
              <h3>{shown.title}</h3>
              <SourceFacts c={shown} />
              {shown.excerpt && <blockquote>{shown.excerpt}</blockquote>}
              {shown.attribution && <small>{shown.attribution}</small>}
              {shown.url && (
                <a href={shown.url} target="_blank" rel="noreferrer noopener">
                  Mở trên {siteOf(shown.url)} <ExternalLink aria-hidden />
                </a>
              )}
            </>
          )}
        </div>
      )}
    </EvidenceContext.Provider>
  );
}

function SourceFacts({ c }: { c: Citation }) {
  const at = where(c);
  return (
    <dl className="facts">
      <dt>Loại tài liệu</dt>
      <dd>{SOURCE_LABEL[c.source_type]}</dd>
      <dt>Đánh giá nguồn</dt>
      <dd>{TRUST_LABEL[c.trust_level]}</dd>
      {at && (
        <>
          <dt>Vị trí</dt>
          <dd>{at}</dd>
        </>
      )}
    </dl>
  );
}

export function Marker({ id }: { id: string }) {
  const { anchor, open } = useContext(EvidenceContext);
  const n = id.slice(1);
  return (
    <a className="mark" href={`#${anchor}-${id}`} aria-label={`nguồn ${n}`} onClick={(e) => open(id, e)}>
      {n}
    </a>
  );
}

/** "[c1]" markers in the text become links to the matching source. */
export const withMarkers = (text: string): ReactNode[] =>
  text.split(/\s*\[(c\d+)\]/).map((part, i) => (i % 2 === 1 ? <Marker key={i} id={part} /> : part));

/** The sources of one reply, always in sight below the text that uses them (NFR-02). */
export function Sources({ citations }: { citations: Citation[] }) {
  const { anchor } = useContext(EvidenceContext);
  if (citations.length === 0) return null;
  return (
    <div className="sources">
      <h3>Căn cứ</h3>
      <ol>
        {citations.map((c) => (
          <li key={c.citation_id} id={`${anchor}-${c.citation_id}`}>
            <span className="source-n" aria-hidden>
              {c.citation_id.slice(1)}
            </span>
            <p>
              {c.url ? (
                <a href={c.url} target="_blank" rel="noreferrer noopener">
                  {c.title}
                  {"\u00a0"}
                  <ExternalLink aria-hidden />
                </a>
              ) : (
                <span>{c.title}</span>
              )}
              <small>{[c.url && siteOf(c.url), SOURCE_LABEL[c.source_type], where(c), c.attribution].filter(Boolean).join(" · ")}</small>
            </p>
          </li>
        ))}
      </ol>
    </div>
  );
}
