import { createEvent, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { Composer } from "@/components/Composer";
import { Reply } from "@/components/Reply";
import { slotText } from "@/lib/labels";
import { step } from "./fixtures";

function Box({ onSubmit }: { onSubmit: (v: string) => void }) {
  const [v, setV] = useState("");
  return <Composer value={v} onChange={setV} onSubmit={() => onSubmit(v)} placeholder="" />;
}

test("Enter sends, Shift+Enter breaks the line, Enter inside an input method does neither", async () => {
  const sent = vi.fn();
  render(<Box onSubmit={sent} />);
  const box = screen.getByRole("textbox", { name: "Tin nhắn" });
  await userEvent.type(box, "{Enter}"); // empty: nothing to send
  await userEvent.type(box, "không vắt{Shift>}{Enter}{/Shift}báo 5C");
  const composing = createEvent.keyDown(box, { key: "Enter", isComposing: true });
  fireEvent(box, composing);
  expect(sent).not.toHaveBeenCalled();
  await userEvent.type(box, "{Enter}");
  expect(sent).toHaveBeenCalledExactlyOnceWith("không vắt\nbáo 5C");
});

test("a file dropped anywhere on the page is taken; dropped text is left to the browser", () => {
  const onPhoto = vi.fn();
  render(<Composer value="" onChange={() => {}} onSubmit={() => {}} onPhoto={onPhoto} placeholder="" />);
  const text = createEvent.drop(document.body, { dataTransfer: { types: ["text/plain"], files: [] } });
  fireEvent(document.body, text);
  expect(text.defaultPrevented).toBe(false);
  const photo = createEvent.drop(document.body, { dataTransfer: { types: ["Files"], files: [new File(["x"], "x.png", { type: "image/png" })] } });
  fireEvent(document.body, photo);
  expect(photo.defaultPrevented).toBe(true); // otherwise the browser opens the photo in place of the page
  expect(onPhoto).toHaveBeenCalledOnce();
});

test("the limit is announced shortly before it is reached", () => {
  const box = (n: number) => <Composer value={"a".repeat(n)} onChange={() => {}} onSubmit={() => {}} placeholder="" />;
  const { rerender } = render(box(1700));
  expect(screen.queryByText(/ký tự/)).toBeNull();
  rerender(box(1990));
  expect(screen.getByText("Còn 10 ký tự")).toBeInTheDocument();
  rerender(box(2000));
  expect(screen.getByRole("alert")).toHaveTextContent("Đã đủ 2000 ký tự");
});

test("the step is shown once: its paragraph is left out of the text above the card", () => {
  const message = `Bộ lọc bị tắc. [c1]\n\nBước 1: ${step.step!.text} [c1]`;
  render(<Reply reply={{ ...step, message }} anchor="t1" />);
  expect(screen.getByText(/Bộ lọc bị tắc/)).toBeInTheDocument();
  expect(screen.getAllByText(new RegExp(step.step!.text))).toHaveLength(1);
});

test("confirmed slots are named in words", () => {
  expect(slotText({ category_id: "washer", brand_id: "lg", error_code_id: "lg:washer:OE" })).toBe("Máy giặt, LG, mã lỗi OE");
});
