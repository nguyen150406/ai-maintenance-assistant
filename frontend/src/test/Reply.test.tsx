import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Reply } from "@/components/Reply";
import { blocked, step } from "./fixtures";

test("a step shows its safety warning, citation marker and source", async () => {
  const onChoice = vi.fn();
  render(<Reply reply={step} anchor="t2" onChoice={onChoice} />);
  expect(screen.getByRole("alert")).toHaveTextContent("Bộ phận chuyển động");
  expect(screen.getByText("Bước 1/1")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "nguồn 1" })).toHaveAttribute("href", "#t2-c1");
  expect(screen.getByRole("link", { name: "Samsung VN laundry troubleshooting" }).closest("li")).toHaveAttribute("id", "t2-c1");
  await userEvent.click(screen.getByRole("button", { name: "Chưa được" }));
  expect(onChoice).toHaveBeenCalledWith("not_resolved");
});

test("old replies show no choice buttons", () => {
  render(<Reply reply={step} anchor="t1" />);
  expect(screen.queryByRole("button")).toBeNull();
});

test("a safety block shows the warning and the reason, even without citations", () => {
  render(<Reply reply={blocked} anchor="t1" summaryHref="/sessions/x/summary" />);
  expect(screen.getByRole("alert")).toHaveTextContent("Nguy cơ chập điện");
  expect(screen.getByText("Dừng lại, tình huống này nguy hiểm")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Xem tóm tắt cho kỹ thuật viên" })).toBeInTheDocument();
});
