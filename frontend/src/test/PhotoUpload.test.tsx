import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { PhotoUpload, photoProblem } from "@/components/PhotoUpload";
import { stubApi } from "./fixtures";

const SID = "6b1f3c2e-2a4d-4f0e-9c1b-7d2e8a9f0b11";
const ocr = {
  status: "uncertain",
  needs_user_confirmation: true,
  candidates: {
    brand_id: [{ value: "samsung", display: "SAMSUNG", confidence: 0.91 }],
    error_code_id: [{ value: "samsung:washer:5C", display: "5C", confidence: 0.62 }],
  },
  raw_text: "SAMSUNG 5C",
};

test("OCR candidates are only used after the user confirms or corrects them", async () => {
  const calls = stubApi({
    [`POST /sessions/${SID}/uploads`]: [201, { upload_id: "u-1", created_at: "x", expires_at: "y", ocr }],
  });
  const onConfirm = vi.fn().mockResolvedValue(undefined);
  render(<PhotoUpload sessionId={SID} onConfirm={onConfirm} />);

  const file = new File([new Uint8Array([0x89, 0x50, 0x4e, 0x47])], "err.png", { type: "image/png" });
  await userEvent.upload(screen.getByLabelText(/Chụp hoặc chọn ảnh/), file);
  expect(await screen.findByText("SAMSUNG 5C")).toBeInTheDocument();
  expect(calls[0].path).toBe(`/sessions/${SID}/uploads`);
  expect(onConfirm).not.toHaveBeenCalled();

  // The user rejects the error code reading and keeps the brand.
  const skips = screen.getAllByLabelText("Không đúng / bỏ qua");
  await userEvent.click(skips[1]);
  await userEvent.click(screen.getByRole("button", { name: "Xác nhận" }));
  expect(onConfirm).toHaveBeenCalledWith({ brand_id: "samsung" }, "u-1");
});

test("a photo of the wrong type or size is refused before anything is sent", () => {
  const photo = (type: string, mb: number) => Object.defineProperty(new File([], "x", { type }), "size", { value: mb * 1024 * 1024 });
  expect(photoProblem(photo("image/gif", 1))).toMatch(/JPEG hoặc PNG/);
  expect(photoProblem(photo("image/jpeg", 9))).toMatch(/tối đa 8 MB/);
  expect(photoProblem(photo("image/jpeg", 8))).toBeNull();
});

test("the reading of an earlier photo is not shown under a newer one", async () => {
  const answers: ((r: Response) => void)[] = [];
  vi.stubGlobal("fetch", () => new Promise<Response>((r) => answers.push(r)));
  const answer = (i: number, raw_text: string) =>
    answers[i](new Response(JSON.stringify({ upload_id: raw_text, ocr: { ...ocr, raw_text } }), { status: 201, headers: { "Content-Type": "application/json" } }));
  const photo = (name: string) => new File(["x"], name, { type: "image/png" });
  const props = { sessionId: SID, onConfirm: vi.fn() };
  const { rerender } = render(<PhotoUpload {...props} photo={photo("a.png")} />);
  rerender(<PhotoUpload {...props} photo={photo("b.png")} />);
  await vi.waitFor(() => expect(answers).toHaveLength(2));
  answer(1, "SECOND");
  expect(await screen.findByText("SECOND")).toBeInTheDocument();
  answer(0, "FIRST");
  await new Promise((r) => setTimeout(r, 20));
  expect(screen.queryByText("FIRST")).toBeNull();
});
