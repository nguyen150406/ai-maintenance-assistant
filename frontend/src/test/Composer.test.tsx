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

test("a photo dropped on the box is taken; other files are not", () => {
  const onPhoto = vi.fn();
  render(<Composer value="" onChange={() => {}} onSubmit={() => {}} onPhoto={onPhoto} placeholder="" />);
  const form = screen.getByRole("textbox").closest("form")!;
  const drop = (type: string) => fireEvent.drop(form, { dataTransfer: { files: [new File(["x"], "x", { type })] } });
  drop("application/pdf");
  expect(onPhoto).not.toHaveBeenCalled();
  drop("image/png");
  expect(onPhoto).toHaveBeenCalledOnce();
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
