"use client";

import { Camera } from "lucide-react";
import { useState } from "react";
import { api, ok, type OcrResult, type SlotsPatch } from "@/lib/api";
import { SLOT_LABEL } from "@/lib/labels";

type Slot = keyof OcrResult["candidates"];
const SLOTS: Slot[] = ["brand_id", "model_id", "error_code_id"];

/** Photo of the error display or model label → OCR candidates → the user confirms or corrects (FR-03).
 *  Nothing from OCR is used until the user confirms it. */
export function PhotoUpload({
  sessionId,
  onConfirm,
}: {
  sessionId: string;
  onConfirm: (slots: SlotsPatch, uploadId: string) => Promise<void>;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [upload, setUpload] = useState<{ id: string; ocr: OcrResult } | null>(null);
  const [picked, setPicked] = useState<Partial<Record<Slot, string>>>({});

  async function send(file: File) {
    setBusy(true);
    setError(null);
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
      setUpload({ id: res.upload_id, ocr: res.ocr });
      // Preselect the most confident candidate of each slot; the user still has to press confirm.
      const best: Partial<Record<Slot, string>> = {};
      for (const s of SLOTS) {
        const top = res.ocr.candidates[s]?.[0];
        if (top) best[s] = top.value;
      }
      setPicked(best);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function confirm() {
    if (!upload) return;
    setBusy(true);
    try {
      await onConfirm(picked as SlotsPatch, upload.id);
      setUpload(null);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="upload">
      <label className="file">
        <Camera size={22} strokeWidth={1.75} aria-hidden />
        <span>
          Chụp hoặc chọn ảnh màn hình lỗi, tem model
          <small>JPEG hoặc PNG. Bạn kiểm tra lại thông tin trước khi gửi.</small>
        </span>
        <input
          type="file"
          accept="image/jpeg,image/png"
          capture="environment"
          disabled={busy}
          onChange={(e) => e.target.files?.[0] && send(e.target.files[0])}
        />
      </label>
      {busy && <p className="muted">Đang đọc ảnh…</p>}
      {error && <p className="error">{error}</p>}
      {upload && (
        <div className="ocr">
          {upload.ocr.status === "failed" ? (
            <p>Không đọc được ảnh. Hãy chọn thiết bị và mã lỗi bằng tay.</p>
          ) : (
            <p>Hệ thống đọc được những thông tin sau. Kiểm tra lại trước khi xác nhận:</p>
          )}
          {upload.ocr.raw_text && (
            <p className="muted">
              Chữ trên ảnh: <code>{upload.ocr.raw_text}</code>
            </p>
          )}
          {SLOTS.filter((s) => upload.ocr.candidates[s]?.length).map((s) => (
            <fieldset key={s}>
              <legend>{SLOT_LABEL[s]}</legend>
              {upload.ocr.candidates[s]!.map((cand) => (
                <label key={cand.value} className="check">
                  <input
                    type="radio"
                    name={s}
                    checked={picked[s] === cand.value}
                    onChange={() => setPicked({ ...picked, [s]: cand.value })}
                  />
                  {cand.display}{" "}
                  {cand.confidence != null && <span className="muted">({Math.round(cand.confidence * 100)}%)</span>}
                </label>
              ))}
              <label className="check">
                <input
                  type="radio"
                  name={s}
                  checked={picked[s] === undefined}
                  onChange={() => {
                    const next = { ...picked };
                    delete next[s];
                    setPicked(next);
                  }}
                />
                Không đúng / bỏ qua
              </label>
            </fieldset>
          ))}
          <div className="row">
            <button type="button" disabled={busy || Object.keys(picked).length === 0} onClick={confirm}>
              Xác nhận
            </button>
            <button type="button" className="secondary" onClick={() => setUpload(null)}>
              Hủy
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
