import type { Turn } from "./api";

// What must survive a change of page.

/** Text and photo not sent yet: brought from the start page, or kept while the user signs in again.
 *  ponytail: module memory, lost on a reload. */
type Draft = { photo?: File; text?: string };
let draft: (Draft & { path: string }) | null = null;
export const keepDraft = (path: string, d: Draft) => {
  draft = { path, ...d };
};
/** The draft of this page, once. */
export function takeDraft(path: string): Draft {
  if (draft?.path !== path) return {};
  const d = draft;
  draft = null;
  return d;
}

/** Turns being answered, by session: a user who leaves the page and comes back still sees the wait and then the answer. */
export type Waiting = { input: Turn["input"]; known: number; work: Promise<Turn> }; // known: turns before this one
export const waiting = new Map<string, Waiting>();
export function wait(id: string, w: Waiting) {
  const key = `ama-wait-${id}`;
  const done = () => {
    waiting.delete(id);
    // later: a reload also cuts the request off, and a page that is going away does not get to run this
    setTimeout(() => waiting.has(id) || sessionStorage.removeItem(key), 400);
  };
  waiting.set(id, w);
  try {
    sessionStorage.setItem(key, JSON.stringify({ input: w.input, known: w.known, at: Date.now() }));
  } catch {
    // storage full or blocked: only the reload is not covered
  }
  w.work.then(done, done);
}

/** The turn this tab was waiting for when it was reloaded. The server finishes it anyway, so ask until it is there. */
export function resumeWait(id: string, turns: () => Promise<Turn[]>, everyMs = 2500, forMs = 90_000): Waiting | undefined {
  const saved = JSON.parse(sessionStorage.getItem(`ama-wait-${id}`) ?? "null") as { input: Turn["input"]; known: number; at: number } | null;
  if (!saved || Date.now() - saved.at > forMs) return undefined;
  const work = (async () => {
    while (Date.now() - saved.at < forMs) {
      const turn = (await turns().catch((): Turn[] => []))[saved.known];
      if (turn) return turn;
      await new Promise((next) => setTimeout(next, everyMs));
    }
    throw new Error("Chưa nhận được câu trả lời. Bạn hãy gửi lại.");
  })();
  const w = { ...saved, work };
  wait(id, w);
  return w;
}
