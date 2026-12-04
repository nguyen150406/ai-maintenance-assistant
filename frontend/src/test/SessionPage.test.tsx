import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import SessionPage from "@/app/sessions/[id]/page";
import { blocked, question, session, step, stubApi, turn } from "./fixtures";

const SID = "6b1f3c2e-2a4d-4f0e-9c1b-7d2e8a9f0b11";
vi.mock("next/navigation", () => ({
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
    "Kiểm tra kết quả",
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

test("a backend error is shown in Vietnamese", async () => {
  stubApi({
    [`GET /sessions/${SID}`]: session([turn(1, { message: "không vắt" }, question)]),
    [`POST /sessions/${SID}/turns`]: [409, { code: "session_closed", message: "Phiên chẩn đoán đã kết thúc.", request_id: "r" }],
  });
  render(<SessionPage />);
  await userEvent.click(await screen.findByRole("button", { name: "Không" }));
  expect(await screen.findByText("Phiên chẩn đoán đã kết thúc.")).toHaveClass("error");
});
