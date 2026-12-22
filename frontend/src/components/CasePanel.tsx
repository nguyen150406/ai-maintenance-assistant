import { CircleDashed, TriangleAlert } from "lucide-react";
import { DevicePlate } from "@/components/Appliance";
import { StepIcon, outcomeLabel } from "@/components/Reply";
import { siteOf } from "@/components/Evidence";
import { Button } from "@/components/ui";
import type { Slots } from "@/lib/api";
import type { Case } from "@/lib/case";
import { HAZARD_LABEL, codeName, deviceName, modelName } from "@/lib/labels";

/** The case file next to the conversation: device, steps with results, safety notes, documents used.
 *  Beside the chat on wide screens, a sheet on narrow ones. */
export function CasePanel({ slots, data, onEdit }: { slots: Slots; data: Case; onEdit?: () => void }) {
  const { steps, left, warnings, sources } = data; // a closed session lists its steps in the conversation instead
  const code = slots.error_code_id && codeName(slots.error_code_id);
  return (
    <div className="case">
      <section className="hero">
        <DevicePlate category={slots.category_id} code={code} className="large" />
        <h2>{deviceName(slots) || "Chưa rõ thiết bị"}</h2>
        <dl className="facts">
          <dt>Model</dt>
          <dd>{slots.model_id ? <span className="code">{modelName(slots.model_id)}</span> : "Chưa có"}</dd>
          {code && (
            <>
              <dt>Mã lỗi</dt>
              <dd className="code">{code}</dd>
            </>
          )}
        </dl>
        {onEdit && <Button onClick={onEdit}>Bổ sung thông tin</Button>}
      </section>
      {onEdit && steps.length > 0 && (
        <section>
          <h2>Các bước</h2>
          <ol className="trail">
            {steps.map((s) => (
              <li key={s.key} className={s.outcome}>
                <StepIcon outcome={s.outcome} />
                <div>
                  <p>{s.text}</p>
                  <small>{outcomeLabel(s.outcome)}</small>
                </div>
              </li>
            ))}
            {left > 0 && (
              <li className="left">
                <span className="step-mark" aria-hidden>
                  <CircleDashed />
                </span>
                <small>Còn {left} bước nếu chưa hết lỗi</small>
              </li>
            )}
          </ol>
        </section>
      )}
      {warnings.length > 0 && (
        <section>
          <h2>Lưu ý an toàn</h2>
          <ul className="case-notes">
            {warnings.map((w) => (
              <li key={w.message}>
                <TriangleAlert aria-hidden />
                <span>
                  <strong>{HAZARD_LABEL[w.hazard]}:</strong> {w.message}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
      {sources.length > 0 && (
        <section>
          <h2>Tài liệu đã dùng</h2>
          <ul className="case-sources">
            {sources.map((c) => (
              <li key={c.url ?? c.document_id}>
                {c.url ? (
                  <a href={c.url} target="_blank" rel="noreferrer noopener">
                    {c.title}
                  </a>
                ) : (
                  c.title
                )}
                {c.url && <small>{siteOf(c.url)}</small>}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
