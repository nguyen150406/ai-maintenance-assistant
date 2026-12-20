import type { Schemas } from "@/lib/api";
import { PROGRESS, STATE_LABEL, TERMINAL } from "@/lib/labels";

/** Where the diagnosis is in the FSM (AMA-14): progress states, then the terminal one. */
export function StateBar({ state }: { state: Schemas["FsmState"] }) {
  const terminal = TERMINAL.includes(state);
  const at = terminal ? PROGRESS.length : PROGRESS.indexOf(state);
  return (
    <ol className="statebar" aria-label="Tiến trình chẩn đoán">
      {PROGRESS.map((s, i) => (
        <li key={s} className={i < at ? "done" : i === at ? "current" : ""} aria-current={i === at || undefined}>
          {STATE_LABEL[s]}
        </li>
      ))}
      {terminal && (
        <li className={`current end-${state.toLowerCase()}`} aria-current>
          {STATE_LABEL[state]}
        </li>
      )}
    </ol>
  );
}
