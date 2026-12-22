import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import SessionPage from "@/app/sessions/[id]/page";
import { blocked, question, session, step, stubApi, turn } from "./fixtures";

const SID = "6b1f3c2e-2a4d-4f0e-9c1b-7d2e8a9f0b11";
const push = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push }),
  usePathname: () => "/sessions/x",
  useParams: () => ({ id: "6b1f3c2e-2a4d-4f0e-9c1b-7d2e8a9f0b11" }),
  useSearchParams: () => new URLSearchParams(),
}));

test("answering a question posts the choice and shows the next step", async () => {
  const first = turn(1, { message: "Máy giặt Samsung không vắt" }, question);
  const calls = stubApi({
    [`GET /sessions/${SID}`]: session([first]),
    [`POST /sessions/${SID}/turns`]: turn(2, { choice_id: "yes" }, step),
  });
  render(<SessionPage />);
  await userEvent.click(await screen.findByRole("button", { name: "Có" }));

  expect(calls.at(-1)).toMatchObject({ method: "POST", body: { choice_id: "yes" } });
  expect(await screen.findByText("Bước 1/1")).toBeInTheDocument();
  expect(screen.getByText("Có", { selector: ".bubble.user" })).toBeInTheDocument(); // choice label, not id
  expect(screen.getAllByRole("listitem").find((li) => li.getAttribute("aria-current"))).toHaveTextContent(
    "Đang sửa",
  );
  // Only the latest reply is interactive.
  expect(screen.queryByRole("button", { name: "Không" })).toBeNull();
});

test("a blocked session is closed: no composer, link to the technician summary", async () => {
  stubApi({ [`GET /sessions/${SID}`]: session([turn(1, { message: "Ổ cắm có tia lửa" }, blocked)]) });
  render(<SessionPage />);
  expect(await screen.findByText("Phiên chẩn đoán đã kết thúc.")).toBeInTheDocument();
  expect(screen.queryByRole("textbox", { name: "Tin nhắn" })).toBeNull();
  expect(screen.getAllByRole("link", { name: /tóm tắt cho kỹ thuật viên/i }).length).toBeGreaterThan(0);
});

const finished = () => {
  const done = { ...question, kind: "resolved", state: "RESOLVED", choices: [], message: "Tuyệt vời." };
  const old = { ...session([turn(1, { message: "không vắt" }, step), turn(2, { choice_id: "resolved" }, done as typeof question)]), state: "RESOLVED" };
  old.slots = { ...old.slots, category_id: "washer", brand_id: "samsung", error_code_id: "samsung_5c" };
  return old;
};

test("a finished session goes on in the same session", async () => {
  const calls = stubApi({ [`GET /sessions/${SID}`]: finished(), [`POST /sessions/${SID}/turns`]: turn(3, { message: "giờ máy kêu to" }, step) });
  render(<SessionPage />);
  await userEvent.type(await screen.findByRole("textbox", { name: "Tin nhắn" }), "giờ máy kêu to{Enter}");
  expect(await screen.findByText("Bước 1/1")).toBeInTheDocument();
  expect(calls.filter((c) => c.method === "POST")).toHaveLength(1);
  expect(push).not.toHaveBeenCalled();
});

test("a server that keeps finished sessions closed: the next one opens, about the same machine and without the old error code", async () => {
  const closed = [409, { code: "session_closed", message: "Phiên chẩn đoán đã kết thúc.", request_id: "r" }];
  const calls = stubApi({ [`GET /sessions/${SID}`]: finished(), [`POST /sessions/${SID}/turns`]: closed, "POST /sessions": { session: { ...finished(), session_id: "next" }, turn: null } });
  render(<SessionPage />);
  await userEvent.type(await screen.findByRole("textbox", { name: "Tin nhắn" }), "giờ máy kêu to{Enter}");
  await vi.waitFor(() => expect(push).toHaveBeenCalledWith("/sessions/next"));
  expect(calls.at(-1)).toMatchObject({ method: "POST", body: { message: "giờ máy kêu to", slots: { category_id: "washer", brand_id: "samsung" } } });
  expect(calls.at(-1)!.body).not.toHaveProperty("slots.error_code_id");
});

test("a backend error is shown in Vietnamese", async () => {
  stubApi({
    [`GET /sessions/${SID}`]: session([turn(1, { message: "không vắt" }, question)]),
    [`POST /sessions/${SID}/turns`]: [409, { code: "session_closed", message: "Phiên chẩn đoán đã kết thúc.", request_id: "r" }],
  });
  render(<SessionPage />);
  await userEvent.click(await screen.findByRole("button", { name: "Không" }));
  expect(await screen.findByText("Phiên chẩn đoán đã kết thúc.")).toHaveProperty("parentElement.className", "notice tone-danger");
});

test("the answer was recorded but did not arrive: the page catches up and does not ask to send again", async () => {
  const first = turn(1, { message: "không vắt" }, question);
  const calls = stubApi({ [`GET /sessions/${SID}`]: session([first]) });
  render(<SessionPage />);
  const box = await screen.findByRole("textbox", { name: "Tin nhắn" });
  const lost = globalThis.fetch;
  vi.stubGlobal("fetch", async (req: Request) => {
    if (req.method === "GET") return new Response(JSON.stringify(session([first, turn(2, { message: "đồ còn ướt" }, step)])), { headers: { "Content-Type": "application/json" } });
    await lost(req.clone());
    throw new TypeError("Failed to fetch");
  });
  await userEvent.type(box, "đồ còn ướt{Enter}");
  expect(await screen.findByText("Bước 1/1")).toBeInTheDocument();
  expect(calls.filter((c) => c.method === "POST")).toHaveLength(1);
  expect(screen.queryByText(/Failed to fetch|Không kết nối/)).toBeNull();
  expect(box).toHaveValue("");
});

test("no connection: a Vietnamese message, and the text stays together with what was typed since", async () => {
  stubApi({ [`GET /sessions/${SID}`]: session([turn(1, { message: "không vắt" }, question)]) });
  render(<SessionPage />);
  const box = await screen.findByRole("textbox", { name: "Tin nhắn" });
  let cut = () => {};
  const lineCut = new Promise<void>((done) => (cut = done));
  vi.stubGlobal("fetch", () => lineCut.then(() => Promise.reject(new TypeError("Failed to fetch"))));
  await userEvent.type(box, "câu một{Enter}câu hai");
  cut();
  expect(await screen.findByText(/Không kết nối được máy chủ/)).toBeInTheDocument();
  expect(box).toHaveValue("câu một\ncâu hai");
});

test("reloaded while waiting: the message is still there, and the answer comes in by itself", async () => {
  const first = turn(1, { message: "không vắt" }, question);
  const routes: Record<string, unknown> = { [`GET /sessions/${SID}`]: session([first]) };
  stubApi(routes);
  sessionStorage.setItem(`ama-wait-${SID}`, JSON.stringify({ input: { message: "đồ còn ướt" }, known: 1, at: Date.now() }));
  render(<SessionPage />);
  expect(await screen.findByText("đồ còn ướt")).toBeInTheDocument();
  expect(screen.queryByText("Bước 1/1")).toBeNull();
  routes[`GET /sessions/${SID}`] = session([first, turn(2, { message: "đồ còn ướt" }, step)]);
  expect(await screen.findByText("Bước 1/1", {}, { timeout: 4000 })).toBeInTheDocument();
  expect(screen.getAllByText("đồ còn ướt")).toHaveLength(1);
});
