import { render, screen } from "@testing-library/react";
import { Reply } from "@/components/Reply";
import { caseOf } from "@/lib/case";
import { matches } from "@/lib/search";
import { blocked, question, session, step, turn } from "./fixtures";

const at = (index: number, total = 4) => ({ ...step, step: { ...step.step!, index, total } });
const say = { message: "máy giặt không vắt" };

test("each step gets the result given in the next turn; later steps are only counted", () => {
  const c = caseOf(session([turn(1, say, at(1)), turn(2, { choice_id: "not_resolved" }, at(2)), turn(3, { message: "nắp ở đâu?" }, at(2))]));
  expect(c.steps.map((s) => s.outcome)).toEqual(["not_resolved", "open", "current"]);
  expect(c.left).toBe(2);
  expect(c.warnings).toHaveLength(1); // the same warning and source came three times
  expect(c.sources).toHaveLength(1);
});

test("the answer being sent already closes the step", () => {
  const c = caseOf(session([turn(1, say, at(1))]), { choice_id: "resolved" });
  expect(c.steps[0].outcome).toBe("resolved");
});

test("a closed session has no current step and nothing left to do", () => {
  const c = caseOf(session([turn(1, say, at(1)), turn(2, { message: "có mùi khét" }, blocked)]));
  expect(c.steps[0].outcome).toBe("open");
  expect(c.left).toBe(0);
});

test("a finished step folds but keeps its warning, text and source", () => {
  render(<Reply reply={step} anchor="t1" outcome="not_resolved" />);
  expect(screen.getByText("Chưa hết lỗi")).toBeInTheDocument();
  expect(screen.getByText(/Chờ lồng dừng hẳn/)).toBeInTheDocument();
  expect(document.getElementById("t1-c1")).toBeInTheDocument();
});

test("a safety stop is announced even when the reply has no warning entries", () => {
  render(<Reply reply={{ ...blocked, warnings: [], message: "Không chạm vào thiết bị. Ngắt cầu dao tổng." }} anchor="t1" />);
  expect(screen.getByRole("alert")).toHaveTextContent("Dừng lại");
  expect(screen.getAllByRole("listitem").map((li) => li.textContent)).toEqual(["Không chạm vào thiết bị.", "Ngắt cầu dao tổng."]);
});

test("a question is not a step", () => {
  expect(caseOf(session([turn(1, say, question)])).steps).toEqual([]);
});

test("search ignores marks, case and word order", () => {
  expect(matches("Máy giặt Samsung · mã lỗi 5C", "5c may giat")).toBe(true);
  expect(matches("Tủ lạnh đóng tuyết", "dong tuyet")).toBe(true);
  expect(matches("Tủ lạnh", "tivi")).toBe(false);
  expect(matches("Tủ lạnh", " ")).toBe(true);
});
