import { Pencil } from "lucide-react";
import { DeviceTile } from "@/components/Appliance";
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
        {slots.category_id && <DeviceTile category={slots.category_id} code={code} className="large" />}
        <div className="hero-name">
          <div>
            <h2>{deviceName(slots) || "Chưa rõ thiết bị"}</h2>
            <p>{slots.model_id ? <span className="code">{modelName(slots.model_id)}</span> : "Chưa có model"}</p>
          </div>
          {code && (
            <span className="readout" aria-label={`Mã lỗi ${code}`}>
              {code}
            </span>
          )}
        </div>
        {onEdit && (
          <Button className="case-edit" onClick={onEdit}>
            <Pencil size={15} aria-hidden /> Bổ sung thông tin
          </Button>
        )}
      </section>
      {onEdit && steps.length > 0 && (
        <section>
          <h2>Các bước</h2>
          <ol className="trail">
            {steps.map((s) => (
              <li key={s.key} className={s.outcome}>
                <StepIcon outcome={s.outcome} n={s.index} />
                <div>
                  <p>{s.text}</p>
                  <small>{outcomeLabel(s.outcome)}</small>
                </div>
              </li>
            ))}
            {left > 0 && (
              <li className="left">
                <span className="step-n" aria-hidden />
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
                <strong>{HAZARD_LABEL[w.hazard]}.</strong> {w.message}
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
