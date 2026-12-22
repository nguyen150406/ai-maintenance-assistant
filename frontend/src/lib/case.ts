import type { Schemas, SessionDetail, Turn } from "./api";
import { TERMINAL } from "./labels";

export type Outcome = "current" | "resolved" | "not_resolved" | "open"; // open: the user wrote something else instead of a result
export type CaseStep = { key: string; index: number; total?: number; text: string; outcome: Outcome };
export type Case = { steps: CaseStep[]; warnings: Schemas["SafetyWarning"][]; sources: Schemas["Citation"][] };

/** How a step ended: read from the answer in the next turn (or from the one being sent). */
export function outcomeOf(turns: Turn[], i: number, pending: Turn["input"] | null, closed: boolean): Outcome {
  const next = turns[i + 1]?.input ?? (i === turns.length - 1 ? pending : null);
  if (!next) return closed ? "open" : "current";
  return next.choice_id === "resolved" || next.choice_id === "not_resolved" ? next.choice_id : "open";
}

/** Which plan each turn belongs to: steps count up inside a plan, and a new answer may bring a plan that starts again. */
export function planOf(turns: Turn[]): number[] {
  let plan = 0;
  let last = 0;
  return turns.map(({ reply: { step } }) => {
    if (step) {
      if (step.index <= last) plan++;
      last = step.index;
    }
    return plan;
  });
}

/** The session as one case: steps with their results, every safety warning and every source used so far. */
export function caseOf(session: SessionDetail, pending: Turn["input"] | null = null): Case {
  const { turns } = session;
  const closed = TERMINAL.includes(session.state);
  const steps = turns.flatMap(({ turn_id, reply: { step } }, i): CaseStep[] =>
    step ? [{ key: turn_id, index: step.index, total: step.total, text: step.text, outcome: outcomeOf(turns, i, pending, closed) }] : [],
  );
  return {
    steps,
    warnings: unique(turns.flatMap((t) => t.reply.warnings), (w) => w.message),
    sources: unique(turns.flatMap((t) => t.reply.citations), (c) => c.url ?? c.document_id),
  };
}

const unique = <T>(items: T[], key: (x: T) => string): T[] => [...new Map(items.map((x) => [key(x), x])).values()];
