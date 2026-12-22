"use client";

import { Check, Copy, Download, Printer, Share2 } from "lucide-react";
import { useEffect, useState } from "react";
import { siteOf } from "@/components/Evidence";
import { DevicePlate } from "@/components/Appliance";
import { Dial } from "@/components/icons";
import { StepIcon, Support } from "@/components/Reply";
import { Button, btn, toast } from "@/components/ui";
import { api, ok, type EscalationSummary } from "@/lib/api";
import { caseOf, type Case } from "@/lib/case";
import { CATEGORY_LABEL, HAZARD_LABEL, REASON_LABEL, fmtTime } from "@/lib/labels";

const OUTCOME = { resolved: "Đã hết lỗi", not_resolved: "Đã làm, chưa hết lỗi", skipped: "Bỏ qua", unknown: "Chưa rõ" };
export const deviceOf = ({ device: d }: EscalationSummary) => [d.category, d.brand].filter(Boolean).join(" ") || "Thiết bị chưa rõ";
/** The summary names the category in Vietnamese; the icon needs its id. */
export const categoryOf = (s: EscalationSummary) => Object.keys(CATEGORY_LABEL).find((k) => CATEGORY_LABEL[k] === s.device.category);

/** Hand-off sheet for a technician (FR-11), on screen and on paper. The safety notes and documents come from the
 *  session itself; when it was deleted, the sheet shows the summary alone. */
export function Report({ summary }: { summary: EscalationSummary }) {
  const [data, setData] = useState<Case | null>(null);
  const { session_id } = summary;
  useEffect(() => {
    ok(api.GET("/sessions/{session_id}", { params: { path: { session_id } } })).then((s) => setData(caseOf(s)), () => {});
  }, [session_id]);

  return (
    <article className="report">
      <header className="paper-only">
        <h2>Phiếu bàn giao kỹ thuật</h2>
        <Dial size={24} />
      </header>
      <div className="report-device">
        <DevicePlate category={categoryOf(summary)} code={summary.error_codes[0]} />
        <div>
          <h2>{deviceOf(summary)}</h2>
          <dl className="facts">
            <dt>Model</dt>
            <dd>{summary.device.model_code ? <span className="code">{summary.device.model_code}</span> : "Chưa rõ"}</dd>
            {summary.error_codes.length > 0 && (
              <>
                <dt>Mã lỗi</dt>
                <dd className="code">{summary.error_codes.join(", ")}</dd>
              </>
            )}
          </dl>
        </div>
        <small>
          Phiên <span className="code">{session_id.slice(0, 8)}</span>
          <br /> {fmtTime(summary.generated_at)}
        </small>
      </div>
      <dl className="facts">
        <dt>Triệu chứng</dt>
        <dd>{summary.symptoms.join(", ") || "Chưa rõ"}</dd>
        <dt>Lý do chuyển</dt>
        <dd>{REASON_LABEL[summary.reason]}</dd>
        <Support support={summary.support} />
      </dl>
      {summary.steps_tried.length > 0 && (
        <section>
          <h3>Các bước đã thử</h3>
          <ol className="tried">
            {summary.steps_tried.map((s, i) => (
              <li key={i}>
                <StepIcon outcome={s.outcome === "resolved" || s.outcome === "not_resolved" ? s.outcome : "open"} />
                <p>{s.text}</p>
                <small>{OUTCOME[s.outcome]}</small>
              </li>
            ))}
          </ol>
        </section>
      )}
      {data && data.warnings.length > 0 && (
        <section>
          <h3>Lưu ý an toàn đã báo</h3>
          <ul className="plain">
            {data.warnings.map((w) => (
              <li key={w.message}>
                {HAZARD_LABEL[w.hazard]}: {w.message}
              </li>
            ))}
          </ul>
        </section>
      )}
      {data && data.sources.length > 0 && (
        <section>
          <h3>Tài liệu đã dùng</h3>
          <ul className="plain">
            {data.sources.map((c) => (
              <li key={c.url ?? c.document_id}>
                {c.url ? (
                  <a href={c.url} target="_blank" rel="noreferrer noopener">
                    {c.title}
                  </a>
                ) : (
                  c.title
                )}
                {c.url && <small> {siteOf(c.url)}</small>}
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}

/** Copies text. The clipboard API exists only on https and localhost; a phone that opens the demo through the
 *  laptop's address (plain http) gets the old way. */
async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const box = Object.assign(document.createElement("textarea"), { value: text, readOnly: true });
    box.style.cssText = "position:fixed;top:0;opacity:0";
    document.body.append(box);
    box.select();
    const done = document.execCommand?.("copy") ?? false;
    box.remove();
    return done;
  }
}

/** Ways to get the sheet to the technician; with `main`, the first one is the main action of the page. Share appears only where the device supports it (phones). */
export function ReportActions({ summary, main }: { summary: EscalationSummary; main?: boolean }) {
  const [canShare, setCanShare] = useState(false);
  const [copied, setCopied] = useState(false);
  useEffect(() => setCanShare(Boolean(navigator.share)), []);
  useEffect(() => {
    if (!copied) return;
    const back = setTimeout(() => setCopied(false), 2000);
    return () => clearTimeout(back);
  }, [copied]);
  const { text, session_id } = summary;
  return (
    <div className="report-actions">
      {canShare && (
        <Button className="share" variant={main ? "primary" : "secondary"} onClick={() => navigator.share({ title: `Bàn giao: ${deviceOf(summary)}`, text }).catch(() => {})}>
          <Share2 aria-hidden /> Gửi cho kỹ thuật viên
        </Button>
      )}
      <Button
        className={main && !canShare ? "share" : ""}
        variant={main && !canShare ? "primary" : "secondary"}
        aria-label="Chép nội dung phiếu"
        onClick={async () => {
          const done = await copyText(text);
          setCopied(done);
          toast(done ? "Đã chép nội dung phiếu" : "Trình duyệt không cho chép. Hãy dùng nút Tải.");
        }}
      >
        {copied ? <Check key="done" className="swap" aria-hidden /> : <Copy key="copy" className="swap" aria-hidden />} Chép
      </Button>
      <a className={btn()} aria-label="Tải phiếu xuống" href={`data:text/plain;charset=utf-8,${encodeURIComponent(text)}`} download={`ban-giao-${session_id.slice(0, 8)}.txt`}>
        <Download aria-hidden /> Tải
      </a>
      <Button aria-label="In phiếu" onClick={() => window.print()}>
        <Printer aria-hidden /> In
      </Button>
    </div>
  );
}
