import { useEffect, useRef } from "react";
import { SIGNED_OUT, type Turn } from "./api";

// What must survive a change of page.

/** Text and photo not sent yet: brought from the start page, kept while the user signs in again, or given back by a
 *  message that failed (`error`) after the user left its page.
 *  ponytail: module memory, lost on a reload. */
type Draft = { photo?: File; text?: string; error?: string; missed?: Missed };
/** A message that failed for us; the server may still have answered it. */
export type Missed = Pick<Waiting, "input" | "known">;
const drafts = new Map<string, Draft>();
export const keepDraft = (path: string, d: Draft) => void drafts.set(path, d);
/** The draft of this page, once. */
export function takeDraft(path: string): Draft {
  const d = drafts.get(path) ?? {};
  drafts.delete(path);
  return d;
}
/** Keeps what is typed on this page when the server signs the user out, whichever request found out. */
export function useKeepText(path: string, text: string) {
  const typed = useRef(text);
  typed.current = text;
  useEffect(() => {
    const keep = () => typed.current.trim() && keepDraft(path, { text: typed.current });
    window.addEventListener(SIGNED_OUT, keep);
    return () => window.removeEventListener(SIGNED_OUT, keep);
  }, [path]);
  return typed;
}
/** Another person uses this tab now. */
export function forgetAll() {
  drafts.clear();
  waiting.clear();
  sessionStorage.clear();
}

/** Turns being answered, by session: a user who leaves the page and comes back still sees the wait and then the answer. */
export type Waiting = {
  input: Turn["input"];
  known: number; // turns before this one
  work: Promise<Turn>;
  at?: number; // when it was sent, if that was before a reload
  shownBy?: object; // the page that shows it now; an earlier one leaves the outcome to it
};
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
    sessionStorage.setItem(key, JSON.stringify({ input: w.input, known: w.known, at: w.at ?? Date.now() }));
  } catch {
    // storage full or blocked: only the reload is not covered
  }
  w.work.then(done, done);
}

/** The turn this tab was waiting for when it was reloaded. The server finishes it anyway, so ask until it is there. */
export function resumeWait(id: string, turns: () => Promise<Turn[]>, everyMs = 2500, forMs = 90_000): Waiting | undefined {
  const key = `ama-wait-${id}`;
  const saved = JSON.parse(sessionStorage.getItem(key) ?? "null") as { input: Turn["input"]; known: number; at: number } | null;
  if (!saved || Date.now() - saved.at > forMs) return void sessionStorage.removeItem(key);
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
