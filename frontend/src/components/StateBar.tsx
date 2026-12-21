import type { Schemas } from "@/lib/api";
import { PROGRESS, STATE_LABEL, TERMINAL } from "@/lib/labels";

/** Where the diagnosis is in the FSM (AMA-14): one segment per progress state; the current one is named. */
export function StateBar({ state }: { state: Schemas["FsmState"] }) {
  const terminal = TERMINAL.includes(state);
  const at = terminal ? PROGRESS.length : PROGRESS.indexOf(state);
  return (
    <ol className={`statebar end-${state.toLowerCase()}`} aria-label="Tiến trình chẩn đoán">
      {PROGRESS.map((s, i) => (
        <li key={s} className={i < at ? "done" : i === at ? "current" : ""} aria-current={i === at ? "step" : undefined}>
          <span>{STATE_LABEL[s]}</span>
        </li>
      ))}
      {terminal && (
        <li className="current" aria-current="step">
          <span>{STATE_LABEL[state]}</span>
        </li>
      )}
    </ol>
  );
}
