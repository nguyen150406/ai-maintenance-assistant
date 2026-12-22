"use client";

import { ImagePlus, Maximize2 } from "lucide-react";
import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { Button, Dialog, Notice } from "@/components/ui";
import { api, ok, type OcrResult, type SlotsPatch } from "@/lib/api";
import { SLOT_LABEL } from "@/lib/labels";

type Slot = keyof OcrResult["candidates"];
const SLOTS: Slot[] = ["brand_id", "model_id", "error_code_id"];
export const PHOTO_TYPES = "image/jpeg,image/png";
const MAX_MB = 8; // the backend's limit (upload_max_mb)

/** Why a photo cannot be sent, before anything is created or uploaded. */
export const photoProblem = (f: File) =>
  !PHOTO_TYPES.split(",").includes(f.type)
    ? "Chỉ nhận ảnh JPEG hoặc PNG. Hãy chọn ảnh khác."
    : f.size > MAX_MB * 1024 * 1024
      ? `Ảnh này nặng ${Math.ceil(f.size / 1024 / 1024)} MB, chỉ nhận tối đa ${MAX_MB} MB. Hãy chụp lại hoặc chọn ảnh nhỏ hơn.`
      : null;

/** For a file input: hands over the file and forgets it, so the same photo can be chosen again after a failure. */
export const takeFile = (use: (f: File) => void) => (e: ChangeEvent<HTMLInputElement>) => {
  const file = e.target.files?.[0];
  e.target.value = "";
  if (file) use(file);
};

type Props = {
  sessionId: string;
  photo?: File | null; // chosen elsewhere: start page, dropped on or pasted into the message box
  wait?: boolean; // a message is being answered: confirm after it
  onConfirm: (slots: SlotsPatch, uploadId: string) => Promise<void>;
};

/** Photo of the error display or model label → OCR candidates → the user confirms or corrects (FR-03).
 *  Nothing from OCR is used until the user confirms it. */
export function PhotoUpload({ sessionId, photo, wait, onConfirm }: Props) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [upload, setUpload] = useState<{ id: string; ocr: OcrResult } | null>(null);
  const [picked, setPicked] = useState<Partial<Record<Slot, string>>>({});
  const [zoomed, setZoomed] = useState(false);
  const sent = useRef<File | null>(null); // the newest photo; what comes back for an earlier one is dropped

  useEffect(() => {
    if (photo) void send(photo);
  }, [photo]);
  useEffect(() => () => void (preview && URL.revokeObjectURL(preview)), [preview]);

  function reset() {
    setUpload(null);
    setPreview(null);
    setError(null);
    setZoomed(false);
  }
  async function send(file: File) {
    if (sent.current === file) return;
    sent.current = file;
    reset();
    setBusy(false);
    const problem = photoProblem(file);
    if (problem) return setError(problem);
    setPreview(URL.createObjectURL?.(file) ?? null);
    setBusy(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await ok(
        api.POST("/sessions/{session_id}/uploads", {
          params: { path: { session_id: sessionId } },
          body: form as never, // multipart: sent as is
          bodySerializer: () => form,
        }),
      );
      if (sent.current !== file) return;
      setUpload({ id: res.upload_id, ocr: res.ocr });
      // Preselect the most confident candidate of each slot; the user still has to press confirm.
      const best: Partial<Record<Slot, string>> = {};
      for (const s of SLOTS) {
        const top = res.ocr.candidates[s]?.[0];
        if (top) best[s] = top.value;
      }
      setPicked(best);
      setBusy(false);
    } catch (e) {
      if (sent.current !== file) return;
      reset();
      setError((e as Error).message);
      setBusy(false);
    }
  }

  async function confirm() {
    if (!upload) return;
    setBusy(true);
    try {
      await onConfirm(picked as SlotsPatch, upload.id);
      reset();
    } catch {
      // the page shows why, above the message box; what the user picked stays
    } finally {
      setBusy(false);
    }
  }
  const pick = (s: Slot, value?: string) => {
    const next = { ...picked, [s]: value };
    if (value === undefined) delete next[s];
    setPicked(next);
  };
  const failed = upload?.ocr.status === "failed";

  return (
    <div className="upload">
      {error && <Notice tone="danger" role="alert">{error}</Notice>}
      {!busy && !upload && (
        <label className="file">
          <ImagePlus aria-hidden />
          <span>
            Chụp hoặc chọn ảnh màn hình lỗi, tem model
            <small>JPEG hoặc PNG, tối đa {MAX_MB} MB. Bạn kiểm tra lại thông tin trước khi gửi.</small>
          </span>
          <input type="file" accept={PHOTO_TYPES} onChange={takeFile(send)} />
        </label>
      )}
      {(busy || upload) && (
        <div className="photo">
          {preview && (
            <button type="button" className="zoom" aria-label="Xem ảnh lớn" onClick={() => setZoomed(true)}>
              <img src={preview} alt="Ảnh bạn vừa chọn" className={busy && !upload ? "reading" : undefined} />
              <Maximize2 aria-hidden />
            </button>
          )}
          <Dialog sheet="photo" open={zoomed && preview !== null} onClose={() => setZoomed(false)} title="Ảnh lỗi">
            <img src={preview ?? undefined} alt="Ảnh bạn vừa chọn, cỡ lớn" />
          </Dialog>
          {!upload && <p role="status">Đang đọc ảnh…</p>}
          {upload && (
            <div className="ocr">
              {failed ? (
                <p>Không đọc được ảnh. Hãy chọn thiết bị và mã lỗi bằng tay, hoặc chụp lại gần và rõ hơn.</p>
              ) : (
                <p>Kiểm tra lại thông tin đọc được trước khi xác nhận.</p>
              )}
              {upload.ocr.raw_text && (
                <p className="muted">
                  Chữ trên ảnh: <span className="code">{upload.ocr.raw_text}</span>
                </p>
              )}
              {SLOTS.filter((s) => upload.ocr.candidates[s]?.length).map((s) => (
                <fieldset key={s} className="chips">
                  <legend>{SLOT_LABEL[s]}</legend>
                  {upload.ocr.candidates[s]!.map((cand) => (
                    <label key={cand.value} className="chip">
                      <input type="radio" name={s} checked={picked[s] === cand.value} onChange={() => pick(s, cand.value)} />
                      {cand.display}
                      {cand.confidence != null && <span className="muted">{Math.round(cand.confidence * 100)}%</span>}
                    </label>
                  ))}
                  <label className="chip">
                    <input type="radio" name={s} checked={picked[s] === undefined} onChange={() => pick(s)} />
                    Không đúng / bỏ qua
                  </label>
                </fieldset>
              ))}
              <div className="actions">
                <Button variant="primary" busy={busy} disabled={wait || Object.keys(picked).length === 0} onClick={confirm}>
                  Xác nhận
                </Button>
                <Button variant="ghost" disabled={busy} onClick={reset}>
                  Chọn ảnh khác
                </Button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
