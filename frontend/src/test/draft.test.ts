import { keepDraft, resumeWait, takeDraft } from "@/lib/draft";

const saved = (secondsAgo: number) =>
  sessionStorage.setItem("ama-wait-s1", JSON.stringify({ input: { message: "x" }, known: 1, at: Date.now() - secondsAgo * 1000 }));

test("a draft is given back once, to its own page", () => {
  keepDraft("/", { text: "a" });
  keepDraft("/sessions/1", { text: "b" });
  expect(takeDraft("/")).toEqual({ text: "a" });
  expect(takeDraft("/")).toEqual({});
  expect(takeDraft("/sessions/1")).toEqual({ text: "b" });
});

test("a wait that is over is forgotten; one that goes on keeps the time it was sent", async () => {
  saved(91);
  expect(resumeWait("s1", async () => [])).toBeUndefined();
  expect(sessionStorage.length).toBe(0);

  saved(89.95);
  const w = resumeWait("s1", async () => [], 10);
  expect(Date.now() - JSON.parse(sessionStorage.getItem("ama-wait-s1")!).at).toBeGreaterThan(89_000);
  await expect(w!.work).rejects.toThrow("Chưa nhận được câu trả lời");
});
