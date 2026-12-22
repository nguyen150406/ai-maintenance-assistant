import { render, screen } from "@testing-library/react";
import { Reply } from "@/components/Reply";
import { caseOf, planOf, warningsOf } from "@/lib/case";
import { matches } from "@/lib/search";
import { blocked, question, session, step, turn } from "./fixtures";

const at = (index: number, total = 4) => ({ ...step, step: { ...step.step!, index, total } });
const say = { message: "máy giặt không vắt" };

test("each step gets the result given in the next turn", () => {
  const c = caseOf(session([turn(1, say, at(1)), turn(2, { choice_id: "not_resolved" }, at(2)), turn(3, { message: "nắp ở đâu?" }, at(2))]));
  expect(c.steps.map((s) => s.outcome)).toEqual(["not_resolved", "open", "current"]);
  expect(c.warnings).toHaveLength(1); // the same warning and source came three times
  expect(c.sources).toHaveLength(1);
});

test("the answer being sent already closes the step", () => {
  const c = caseOf(session([turn(1, say, at(1))]), { choice_id: "resolved" });
  expect(c.steps[0].outcome).toBe("resolved");
});

test("a closed session has no current step", () => {
  const c = caseOf(session([turn(1, say, at(1)), turn(2, { message: "có mùi khét" }, blocked)]));
  expect(c.steps[0].outcome).toBe("open");
});

test("a finished step folds but keeps its warning, text and source", () => {
  render(<Reply reply={step} anchor="t1" outcome="not_resolved" />);
  expect(screen.getByText("Đã làm, chưa hết lỗi")).toBeInTheDocument();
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

test("folding a step does not fold its warning away", () => {
  const warnings = [{ rule_id: "SAF-STEP-002", hazard: "electrical" as const, message: "Rút phích cắm điện trước khi thực hiện." }];
  render(<Reply reply={{ ...step, warnings }} keep={warnings} anchor="t1" outcome="not_resolved" />);
  const said = screen.getAllByText(/Rút phích cắm điện/);
  expect(said).toHaveLength(1);
  expect(said[0].closest("details")).toBeNull();
});

test("the step to do now always shows its warning, whatever else the page keeps", () => {
  const warnings = [{ rule_id: "SAF-STEP-002", hazard: "electrical" as const, message: "Rút phích cắm điện trước khi thực hiện." }];
  render(<Reply reply={{ ...step, warnings }} keep={warnings} anchor="t1" />);
  expect(screen.getByRole("alert")).toHaveTextContent("Rút phích cắm điện");
});

test("a number that a safety stop names can be called; others are not made up", () => {
  const stop = { ...blocked, message: "Không chạm vào thiết bị. Gọi thợ điện; gọi 114 nếu có lửa." };
  const { rerender } = render(<Reply reply={stop} anchor="t1" />);
  expect(screen.getByRole("link", { name: "Gọi 114" })).toHaveAttribute("href", "tel:114");
  rerender(<Reply reply={blocked} anchor="t1" />);
  expect(screen.queryByRole("link", { name: /Gọi/ })).toBeNull();
});

test("a plan that starts again at step 1 is a new plan", () => {
  expect(planOf([turn(1, say, at(1)), turn(2, say, at(2)), turn(3, say, question), turn(4, say, at(1)), turn(5, say, at(2))])).toEqual([0, 0, 0, 1, 1]);
});

test("before the last step the usual answer is the main button, on the last one it is \"fixed\"", () => {
  const { rerender } = render(<Reply reply={at(1, 2)} anchor="t1" onChoice={() => {}} />);
  expect(screen.getByRole("button", { name: "Chưa được" })).toHaveClass("btn-primary");
  rerender(<Reply reply={at(2, 2)} anchor="t1" onChoice={() => {}} />);
  expect(screen.getByRole("button", { name: "Đã khắc phục" })).toHaveClass("btn-primary");
});

test("while a step is done, earlier warnings stand in its card, but not above a step that switches the machine on", () => {
  const warnings = [{ rule_id: "SAF-STEP-002", hazard: "electrical" as const, message: "Rút phích cắm điện trước khi thực hiện." }];
  const doing = (text: string) => ({ ...step, warnings: [], step: { ...step.step!, text } });
  const turns = (text: string) => [turn(1, say, { ...step, warnings }), turn(2, say, doing(text))];
  expect(warningsOf(turns("Mở nắp lọc ở góc dưới."), true)).toEqual({ keep: [[], []], carry: warnings });
  for (const on of ["Cắm điện lại và chạy thử chế độ xả.", "Cắm lại phích rồi thử máy.", "Bật máy lên."]) expect(warningsOf(turns(on), true)).toEqual({ keep: [warnings, []], carry: [] });
  expect(warningsOf(turns("Mở nắp lọc ở góc dưới."), false).keep[0]).toEqual(warnings); // the session has ended
  const ended = [turns("x")[0], turn(2, say, { ...question, kind: "resolved" as const, state: "RESOLVED" as const }), turn(3, say, doing("Dàn đều đồ giặt."))];
  expect(warningsOf(ended, true).carry).toEqual([]); // another problem after the end
});
