"use client";

import { ImagePlus, Menu, SlidersHorizontal, X } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { DevicePlate } from "@/components/Appliance";
import { Composer } from "@/components/Composer";
import { PhotoUpload } from "@/components/PhotoUpload";
import { Reply } from "@/components/Reply";
import { PageSkeleton, useUser } from "@/components/Shell";
import { SlotPicker } from "@/components/SlotPicker";
import { StateBar } from "@/components/StateBar";
import { Thinking } from "@/components/Thinking";
import { Badge, Button, IconButton, LoadError, Notice, PageTitle, btn, toast } from "@/components/ui";
import { ApiError, api, ok, type SessionDetail, type SlotsPatch, type Turn } from "@/lib/api";
import { caseOf, outcomeOf, planOf, warningsOf } from "@/lib/case";
import { keepDraft, resumeWait, takeDraft, useKeepText, wait, waiting, type Missed, type Waiting } from "@/lib/draft";
import { codeName, modelName, shownTitle, slotText, STATE_LABEL, stateTone, TERMINAL } from "@/lib/labels";

type TurnInput = Turn["input"];

/** Diagnostic workspace, in one column: the machine, what was said, the steps, and the one to do now, until a terminal
 *  state (FR-05..FR-10). */
export default function SessionPage() {
  const { id } = useParams<{ id: string }>();
  const { recent, refreshRecent, openMenu } = useUser();
  const router = useRouter();
  const [session, setSession] = useState<SessionDetail | null>(null);
  const [failed, setFailed] = useState<Error | null>(null); // the session could not be opened
  const [error, setError] = useState<string | null>(null); // the last message was not answered
  const [pending, setPending] = useState<TurnInput | null>(null); // the user's turn while the answer is prepared
  const [text, setText] = useState("");
  const [panel, setPanel] = useState<"none" | "photo" | "device">("none");
  const [photo, setPhoto] = useState<File | null>(null);
  const [slots, setSlots] = useState<SlotsPatch>({});
  const turns = useRef<HTMLDivElement>(null);
  const [passed, setPassed] = useState(false); // the name has scrolled away
  const watched = useCallback((el: HTMLElement | null) => {
    if (!el || !("IntersectionObserver" in globalThis)) return;
    const o = new IntersectionObserver(([e]) => setPassed(!e.isIntersecting), { rootMargin: "-30px 0px 0px" });
    o.observe(el);
    return () => o.disconnect();
  }, []);
  const typed = useKeepText(`/sessions/${id}`, text);
  const here = useRef(true);
  const missed = useRef<Missed | null>(null);
  const busy = pending !== null;

  /** The session as the server has it. An answer that is older than what we already show is dropped. */
  const load = useCallback(async () => {
    const fresh = await ok(api.GET("/sessions/{session_id}", { params: { path: { session_id: id } } }));
    setSession((s) => (s && s.turns.length > fresh.turns.length ? s : fresh));
    const late = missed.current;
    if (late && answered(fresh, late)) {
      // It did arrive: take back the error and the text, or the user would send it twice.
      missed.current = null;
      setError(null);
      const { message } = late.input;
      if (message) setText((t) => (t.startsWith(message) ? t.slice(message.length).trimStart() : t));
    }
    return fresh;
  }, [id]);
  const open = useCallback(() => {
    setFailed(null);
    load().catch(setFailed);
  }, [load]);

  useEffect(() => {
    here.current = true;
    const draft = takeDraft(`/sessions/${id}`);
    missed.current = draft.missed ?? null;
    open();
    if (draft.photo) takePhoto(draft.photo);
    if (draft.text) setText(draft.text);
    if (draft.error) setError(draft.error);
    const w = waiting.get(id) ?? resumeWait(id, () => load().then((s) => s.turns)); // sent before the user left or reloaded this page
    if (w) follow(w).then(load).catch(() => {});
    // Another tab, or a phone that slept: catch up when the page is looked at again.
    const back = () => document.visibilityState === "visible" && !waiting.has(id) && load().catch(() => {});
    document.addEventListener("visibilitychange", back);
    const again = setInterval(() => missed.current && back(), 5000);
    return () => {
      here.current = false;
      clearInterval(again);
      document.removeEventListener("visibilitychange", back);
    };
  }, [id, open, load]);
  useEffect(() => {
    // The newest turn goes to the top; when it is too long for the screen, its step does, with the buttons in sight.
    const turn = [...(turns.current?.querySelectorAll<HTMLElement>(".turn") ?? [])].at(-1);
    const card = turn?.querySelector<HTMLElement>(".step");
    const room = innerHeight - 84 - (document.querySelector<HTMLElement>(".dock")?.offsetHeight ?? 0); // less the head and the message box
    const buttons = card?.querySelector(".choices")?.getBoundingClientRect().bottom;
    const long = card && (buttons ?? card.getBoundingClientRect().bottom) - turn!.getBoundingClientRect().top > room;
    (long ? card : turn)?.scrollIntoView?.({ behavior: "smooth", block: long && card.offsetHeight <= room ? "end" : "start" });
  }, [session?.turns.length, pending]);
  const data = useMemo(() => session && caseOf(session, pending), [session, pending]);

  function takePhoto(f: File) {
    setPhoto(f);
    setPanel("photo");
  }
  async function send(input: TurnInput) {
    if (waiting.has(id)) throw new Error("Hãy đợi câu trả lời trước.");
    let known = session?.turns.length ?? 0;
    const late = missed.current;
    if (late) {
      const fresh = await load().catch(() => null);
      if (fresh && answered(fresh, late) && sameInput(late.input, input)) return;
      if (waiting.has(id)) return;
      known = fresh?.turns.length ?? known;
      missed.current = null;
    }
    const work = ok(api.POST("/sessions/{session_id}/turns", { params: { path: { session_id: id } }, body: input }));
    const w: Waiting = { input, known, work };
    wait(id, w);
    if (input.message) setText("");
    return follow(w);
  }
  /** Shows the turn as being answered, then its answer, or why there is none. */
  async function follow(w: Waiting) {
    const { input, known, work } = w;
    const me = (w.shownBy = {});
    setPending(input);
    setError(null);
    try {
      const turn = await work;
      setSession((s) => s && { ...s, state: turn.reply.state, slots: turn.reply.slots, turns: [...s.turns.filter((t) => t.turn_id !== turn.turn_id), turn] });
      if (input.confirmed_slots) {
        // a photo or a device that is not confirmed yet stays open when a typed message is answered
        setPanel("none");
        setPhoto(null);
      }
      refreshRecent();
    } catch (e) {
      if (e instanceof ApiError && e.code === "session_closed" && session && session.state !== "BLOCKED" && TERMINAL.includes(session.state) && input.message) return await goOn(input.message);
      // The server may have answered although the answer did not reach us, or the session was closed in another tab.
      const fresh = await load().catch(() => null);
      if (fresh && answered(fresh, w)) return refreshRecent();
      if (w.shownBy !== me) return;
      const text = [input.message, typed.current].filter(Boolean).join("\n"); // and what was typed since
      const status = e instanceof ApiError ? e.status : 0;
      if (status === 0 || status >= 500) missed.current = { input, known };
      if (status === 401) keepDraft(`/sessions/${id}`, { text });
      else if (!here.current) keepDraft(`/sessions/${id}`, { text, error: (e as Error).message, missed: missed.current ?? undefined });
      setError((e as Error).message);
      setText(text);
      throw e;
    } finally {
      setPending(null);
    }
  }
  /** For a server that takes no more turns once a session has ended (before agent-design.md rows 23-24): what is written
   *  then starts the next session about the same machine, without the old error code. */
  async function goOn(message: string) {
    const { category_id, brand_id, model_id } = session!.slots;
    setPending({ message });
    setError(null);
    setText("");
    try {
      const slots = { ...(category_id && { category_id }), ...(brand_id && { brand_id }), ...(model_id && { model_id }) };
      const next = await ok(api.POST("/sessions", { body: { message, ...(Object.keys(slots).length > 0 && { slots }) } }));
      if (here.current) {
        toast("Phiên cũ đã đóng, mình trả lời tiếp ở phiên mới");
        router.push(`/sessions/${next.session.session_id}`);
      }
      else refreshRecent(); // the user went elsewhere: the answer waits in the sidebar
    } catch (e) {
      const signedOut = e instanceof ApiError && e.status === 401;
      if (signedOut || !here.current) keepDraft(`/sessions/${id}`, { text: message, error: signedOut ? undefined : (e as Error).message });
      setError((e as Error).message);
      setText([message, typed.current].filter(Boolean).join("\n"));
      setPending(null);
    }
  }
  const quietly = (input: TurnInput) => send(input).catch(() => {}); // the error is on the page

  if (!session || !data) {
    if (!failed) return <PageSkeleton />;
    return <LoadError error={failed} title="Không mở được phiên này" back={<Link href="/sessions" className={btn()}>Về lịch sử chẩn đoán</Link>} onRetry={open} />;
  }
  const closed = TERMINAL.includes(session.state);
  const ended = session.state === "BLOCKED"; // a danger: no next question about this machine from here
  const escalated = session.state === "ESCALATED" || session.state === "BLOCKED";
  const last = session.turns.length - 1;
  const plans = planOf(session.turns);
  const said = warningsOf(session.turns, !closed && !pending);
  const firstFinding = session.turns.findIndex((t) => t.reply.step);
  const title = shownTitle(recent.find((s) => s.session_id === id)?.title ?? session.title); // renamed as the device becomes known
  const toggle = (p: "photo" | "device") => {
    const { category_id, brand_id, model_id, error_code_id } = session.slots;
    setSlots({ ...(category_id && { category_id }), ...(brand_id && { brand_id }), ...(model_id && { model_id }), ...(error_code_id && { error_code_id }) });
    setPhoto(null);
    setPanel(panel === p ? "none" : p);
  };
  const { category_id, model_id, error_code_id } = session.slots;

  return (
    <div className="workspace">
      <PageTitle>{title}</PageTitle>
      {/* wide screens: the name and the state stay in sight; narrow ones keep the head itself */}
      <div className={passed ? "mini on" : "mini"} aria-hidden>
        <strong>{title}</strong>
        <Badge tone={stateTone(session.state)}>{STATE_LABEL[session.state]}</Badge>
      </div>
      <header className="chat-head">
        <IconButton label="Mở menu" icon={Menu} side="right" className="to-menu" onClick={openMenu} />
        <DevicePlate category={category_id} code={error_code_id && codeName(error_code_id)} className="large" />
        <div>
          <h1 ref={watched}>{title}</h1>
          <StateBar state={session.state} />
          {category_id && (
            <p className="model">
              Model {model_id ? <span className="code">{modelName(model_id)}</span> : "chưa rõ"}
              {!closed && panel !== "device" && (
                <button type="button" className="text-link" onClick={() => toggle("device")}>
                  {model_id ? "Sửa" : "Bổ sung"}
                </button>
              )}
            </p>
          )}
        </div>
      </header>

      <div className={session.turns.length === 0 && !busy ? "chat fresh" : "chat"}>
        <div className="turns" ref={turns} role="log" aria-label="Cuộc chẩn đoán">
          {session.turns.length === 0 && !busy && panel !== "photo" && (
            <p className="message lead">Hãy tả sự cố, chọn thiết bị hoặc gửi ảnh màn hình lỗi để bắt đầu.</p>
          )}
          {session.turns.map((t, i) => (
            <div key={t.turn_id} className="turn">
              {!isStepResult(t.input, session.turns[i - 1]) && <p className="bubble user">{userText(t.input, session.turns[i - 1])}</p>}
              <Reply
                reply={t.reply}
                anchor={`t${t.seq}`}
                first={i === firstFinding}
                replaced={plans[i] !== plans.at(-1)}
                keep={said.keep[i]}
                carry={i === last ? said.carry : undefined}
                onChoice={!closed && i === last && !busy ? (c) => quietly({ choice_id: c }) : undefined}
                outcome={outcomeOf(session.turns, i, pending, closed)}
                steps={i === last && closed ? data.steps : undefined}
                summaryHref={escalated && i === last ? `/sessions/${id}/summary` : undefined}
              />
            </div>
          ))}
          {pending && (
            <div className="turn">
              {!isStepResult(pending, session.turns[last]) && <p className="bubble user">{userText(pending, session.turns[last])}</p>}
              <Thinking />
            </div>
          )}
          {ended && (
            <div className="closed">
              <p>Phiên chẩn đoán đã kết thúc.</p>
              <Link href="/" className={btn()}>
                Chẩn đoán sự cố khác
              </Link>
            </div>
          )}
        </div>

        {!ended && (
          <div className="dock">
            {error && (
              <Notice tone="danger" role="alert">
                {error}
                {text.trim() && !busy && <Button onClick={() => quietly({ message: text.trim() })}>Gửi lại</Button>}
              </Notice>
            )}
            <Composer
              value={text}
              onChange={setText}
              onSubmit={() => quietly({ message: text.trim() })}
              onPhoto={closed ? undefined : takePhoto}
              busy={busy}
              placeholder={closed ? "Hỏi tiếp về máy này…" : "Trả lời hoặc tả thêm…"}
              tools={
                closed ? undefined : (
                <>
                  <Button variant="ghost" className="tool" aria-label="Ảnh lỗi" aria-pressed={panel === "photo"} onClick={() => toggle("photo")}>
                    <ImagePlus aria-hidden /> <span>Ảnh lỗi</span>
                  </Button>
                  <Button variant="ghost" className="tool" aria-label="Thiết bị" aria-pressed={panel === "device"} onClick={() => toggle("device")}>
                    <SlidersHorizontal aria-hidden /> <span>Thiết bị</span>
                  </Button>
                </>
                )
              }
              panel={
                panel === "none" ? undefined : (
                  <>
                    <div className="panel-head">
                      <h2>{panel === "photo" ? "Ảnh lỗi" : "Thông tin thiết bị"}</h2>
                      <IconButton label="Đóng" icon={X} side="left" onClick={() => setPanel("none")} />
                    </div>
                    {panel === "photo" ? (
                      <PhotoUpload sessionId={id} photo={photo} wait={busy} onConfirm={(confirmed_slots, upload_id) => send({ confirmed_slots, upload_id })} />
                    ) : (
                      <>
                        <SlotPicker value={slots} onChange={setSlots} />
                        <div className="confirm">
                          <Button
                            variant="primary"
                            busy={busy}
                            disabled={Object.keys(slots).length === 0}
                            onClick={() => quietly({ confirmed_slots: slots })}
                          >
                            Xác nhận thiết bị
                          </Button>
                        </div>
                      </>
                    )}
                  </>
                )
              }
            />
          </div>
        )}
      </div>
    </div>
  );
}

const sameInput = (a: TurnInput, b: TurnInput) => (a.message ?? null) === (b.message ?? null) && (a.choice_id ?? null) === (b.choice_id ?? null);
/** The server has a turn for this input, after the ones we knew. */
const answered = (s: SessionDetail, { input, known }: Missed) => s.turns.slice(known).some((t) => sameInput(t.input, input));

/** "Fixed" and "not yet" are shown on the step they answer, not as a message of their own. */
const isStepResult = (input: TurnInput, previous?: Turn) =>
  Boolean(previous?.reply.step) && (input.choice_id === "resolved" || input.choice_id === "not_resolved");

/** What the user did in a turn, as text: the message, the choice label, or the confirmed slots. */
function userText(input: TurnInput, previous?: Turn): string {
  if (input.message) return input.message;
  if (input.choice_id) {
    return previous?.reply.choices?.find((c) => c.id === input.choice_id)?.label ?? input.choice_id;
  }
  return `${input.upload_id ? "Xác nhận từ ảnh" : "Xác nhận"}: ${slotText(input.confirmed_slots ?? {})}`;
}
