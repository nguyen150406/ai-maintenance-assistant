import { Badge } from "@/components/ui";
import type { Schemas } from "@/lib/api";
import { PROGRESS, STATE_LABEL, TERMINAL, stateTone } from "@/lib/labels";

/** Where the diagnosis is in the FSM (AMA-14). Everyone sees the current state; the others are read by screen readers. */
export function StateBar({ state }: { state: Schemas["FsmState"] }) {
  const states = TERMINAL.includes(state) ? [...PROGRESS, state] : PROGRESS;
  return (
    <ol className="statebar" aria-label="Tiến trình chẩn đoán">
      {states.map((s) => (
        <li key={s} className={s === state ? undefined : "sr-only"} aria-current={s === state ? "step" : undefined}>
          <Badge tone={stateTone(s)}>{STATE_LABEL[s]}</Badge>
        </li>
      ))}
    </ol>
  );
}
