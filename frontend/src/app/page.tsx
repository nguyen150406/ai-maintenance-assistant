"use client";

import { ImagePlus, Menu } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Appliance } from "@/components/Appliance";
import { Composer } from "@/components/Composer";
import { PHOTO_TYPES, photoProblem, takeFile } from "@/components/PhotoUpload";
import { useUser } from "@/components/Shell";
import { DeviceIcon } from "@/components/icons";
import { Thinking } from "@/components/Thinking";
import { IconButton, Notice, PageTitle, Select } from "@/components/ui";
import { ApiError, api, ok } from "@/lib/api";
import { keepDraft, takeDraft, useKeepText } from "@/lib/draft";
import { CATEGORY_LABEL, shownTitle, TERMINAL } from "@/lib/labels";

const EXAMPLES: Record<string, string[]> = {
  washer: ["Máy giặt Samsung báo lỗi 5C", "Máy giặt không vắt, đồ còn ướt sũng", "Máy giặt rung lắc, kêu rất to"],
  air_conditioner: ["Máy lạnh chạy nhưng không mát", "Dàn lạnh nhỏ nước xuống tường", "Máy lạnh Daikin báo lỗi U4"],
  refrigerator: ["Tủ lạnh đóng tuyết dày ở ngăn đá", "Ngăn mát không lạnh, ngăn đá vẫn lạnh", "Tủ lạnh chảy nước ra sàn"],
  television: ["Tivi có tiếng nhưng không có hình", "Tivi Samsung không vào được wifi", "Tivi tự tắt sau vài phút"],
  cooktop: ["Bếp từ không nhận nồi", "Bếp từ Bosch báo lỗi E7"],
  rice_cooker: ["Nồi cơm điện nấu cơm bị nhão", "Nồi cơm Cuckoo bấm nút không lên"],
  pressure_cooker: ["Nồi áp suất xì hơi quanh nắp", "Nấu xong nắp nồi áp suất không mở được"],
  air_fryer: ["Nồi chiên chạy nhưng không nóng", "Nồi chiên không dầu không lên nguồn"],
  oven: ["Lò nướng không nóng", "Cách làm sạch dầu mỡ trong lò nướng"],
  range_hood: ["Máy hút mùi chạy mà vẫn còn mùi", "Cách rửa lưới lọc mỡ của máy hút mùi"],
  dishwasher: ["Máy rửa chén không xả nước", "Máy rửa bát Panasonic báo lỗi F03"],
  kettle: ["Cách tẩy cặn trắng trong ấm siêu tốc", "Ấm siêu tốc không tự ngắt khi sôi"],
  blender: ["Máy xay sinh tố đang chạy thì dừng", "Cối xay sinh tố rỉ nước ở đáy"],
  freezer: ["Tủ đông bám tuyết dày", "Tủ đông không lạnh"],
  ro_purifier: ["Máy lọc nước chảy yếu", "Máy lọc nước Karofi báo lỗi ER8"],
  water_dispenser: ["Cây nước nóng lạnh không lạnh", "Bấm vòi cây nước nhưng nước không ra"],
  water_heater: ["Bình Ariston sáng đèn mà nước không nóng", "Nước nóng chảy ra yếu"],
  dryer: ["Máy sấy chạy lâu mà đồ vẫn ẩm", "Máy sấy Electrolux báo lỗi E32"],
  iron: ["Bàn ủi hơi nước nhỏ giọt ướt áo", "Bàn ủi không phun hơi nước"],
  vacuum_cleaner: ["Máy hút bụi cầm tay hút yếu", "Máy hút bụi chạy một lúc thì tắt"],
  robot_vacuum: ["Robot hút bụi không tự về trạm sạc", "Robot Xiaomi lau nhà mà khăn khô"],
  fan: ["Quạt kêu ù ù nhưng cánh không quay", "Quạt quay chậm ở mọi tốc độ"],
  air_cooler: ["Quạt điều hòa thổi ra gió nóng", "Quạt điều hòa có mùi hôi tanh"],
  air_purifier: ["Máy lọc không khí luôn sáng đèn đỏ", "Máy lọc khí Sharp báo lỗi C3"],
  dehumidifier: ["Máy hút ẩm chạy mà khay không có nước", "Máy hút ẩm Electrolux báo lỗi E1"],
  room_heater: ["Máy sưởi dầu tự ngắt sau một lúc", "Máy sưởi không nóng"],
};
const DRAWN = ["washer", "air_conditioner", "refrigerator", "television"];
const OTHERS = {
  "Nhà bếp": ["cooktop", "rice_cooker", "pressure_cooker", "air_fryer", "oven", "range_hood", "dishwasher", "kettle", "blender", "freezer"],
  "Nước uống, nước nóng": ["ro_purifier", "water_dispenser", "water_heater"],
  "Giặt sấy, dọn nhà": ["dryer", "iron", "vacuum_cleaner", "robot_vacuum"],
  "Không khí, nhiệt độ": ["fan", "air_cooler", "air_purifier", "dehumidifier", "room_heater"],
};

/** Start a diagnosis: describe the problem, start from a photo, or pick a device and one of its common problems. */
export default function NewSessionPage() {
  const router = useRouter();
  const { recent, refreshRecent, openMenu } = useUser();
  const [message, setMessage] = useState("");
  const [category, setCategory] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<string | null>(null); // shown as the first message while the answer is prepared
  const [opening, setOpening] = useState(false); // the session for a photo is being created
  const input = useRef<HTMLTextAreaElement>(null);
  const here = useRef(true);
  useKeepText("/", message);
  const unfinished = recent.find((s) => !TERMINAL.includes(s.state));

  useEffect(() => {
    here.current = true;
    const draft = takeDraft("/"); // typed before the sign-in ran out, or failed after the user left
    if (draft.text) setMessage(draft.text);
    if (draft.error) setError(draft.error);
    return () => void (here.current = false);
  }, []);

  /** With a photo the session starts empty: the user confirms what was read, then the text is sent with it in view. */
  async function start(text: string, photo?: File) {
    const problem = photo && photoProblem(photo);
    setError(problem ?? null);
    if (problem) return;
    if (photo) setOpening(true);
    else setSent(text);
    try {
      const slots = category ? { category_id: category } : undefined;
      const body = photo ? undefined : { message: text, ...(slots && { slots }) };
      const created = await ok(api.POST("/sessions", { body }));
      const page = `/sessions/${created.session.session_id}`;
      if (!here.current) return refreshRecent(); // the user went elsewhere: the answer waits in the sidebar
      if (photo) keepDraft(page, { photo, text });
      router.push(page);
    } catch (e) {
      const signedOut = e instanceof ApiError && e.status === 401;
      if (signedOut || !here.current) keepDraft("/", { text, error: signedOut ? undefined : (e as Error).message });
      setError((e as Error).message);
      setMessage(text);
      setSent(null);
      setOpening(false);
    }
  }

  if (sent !== null) {
    return (
      <div className="workspace">
        <PageTitle>Phiên chẩn đoán mới</PageTitle>
        <header className="chat-head">
          <IconButton label="Mở menu" icon={Menu} side="right" className="to-menu" onClick={openMenu} />
          <div>
            <h1>Phiên chẩn đoán mới</h1>
          </div>
        </header>
        <div className="chat">
          <div className="turns">
            <div className="turn">
              <p className="bubble user">{sent}</p>
              <Thinking />
            </div>
          </div>
          <div className="dock">
            <Composer value="" onChange={() => {}} onSubmit={() => {}} busy placeholder="Trả lời hoặc tả thêm…" />
          </div>
        </div>
      </div>
    );
  }
  // Before a machine is chosen: the first example of each one.
  const examples = category ? EXAMPLES[category] : DRAWN.map((c) => EXAMPLES[c][0]);
  const other = category && !DRAWN.includes(category) ? category : "";
  return (
    <div className="start">
      <PageTitle>Chẩn đoán mới</PageTitle>
      <header>
        <h1>
          {greeting()}, <span>máy nào đang trục trặc?</span>
        </h1>
        <p>Chọn máy, tả sự cố hoặc gửi ảnh. AMA dẫn bạn sửa từng bước, theo đúng tài liệu sửa chữa.</p>
      </header>
      <div className="ask">
        <div className="devices" role="group" aria-label="Loại thiết bị">
          {DRAWN.map((c) => (
            <button
              key={c}
              type="button"
              className="device"
              aria-pressed={category === c}
              onClick={() => {
                setCategory(category === c ? null : c);
                input.current?.focus({ preventScroll: true });
              }}
            >
              <Appliance category={c} />
              <span>{CATEGORY_LABEL[c]}</span>
            </button>
          ))}
          <div className={other ? "other picked" : "other"}>
            <Select aria-label="Thiết bị khác" value={other} onChange={(e) => setCategory(e.target.value || null)}>
              <option value="">Thiết bị khác</option>
              {Object.entries(OTHERS).map(([group, ids]) => (
                <optgroup key={group} label={group}>
                  {ids.map((c) => (
                    <option key={c} value={c}>
                      {CATEGORY_LABEL[c]}
                    </option>
                  ))}
                </optgroup>
              ))}
            </Select>
          </div>
        </div>
        <Composer
          tall
          inputRef={input}
          value={message}
          onChange={setMessage}
          onSubmit={() => start(message.trim())}
          onPhoto={(f) => start(message.trim(), f)}
          busy={opening}
          placeholder={category ? `${CATEGORY_LABEL[category]} bị làm sao?` : "Ví dụ: máy giặt Samsung báo lỗi 5C, nước không thoát"}
          tools={
            <label className="btn btn-ghost tool">
              <ImagePlus aria-hidden />
              {opening ? "Đang mở ảnh…" : "Gửi ảnh lỗi"}
              <input type="file" accept={PHOTO_TYPES} disabled={opening} onChange={takeFile((f) => start(message.trim(), f))} />
            </label>
          }
        />
      </div>
      {error && (
        <Notice tone="danger" role="alert">
          {error}
        </Notice>
      )}
      {unfinished && (
        <Link href={`/sessions/${unfinished.session_id}`} className="resume">
          <DeviceIcon category={unfinished.slots.category_id} />
          <span>Đang sửa dở: {shownTitle(unfinished.title)}</span>
          <strong>Tiếp tục</strong>
        </Link>
      )}
      <ul className="examples" aria-label="Câu hỏi mẫu">
        {examples.map((text) => (
          <li key={text}>
            <button type="button" onClick={() => start(text)}>
              {text}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function greeting() {
  const h = new Date().getHours();
  return h < 11 ? "Chào buổi sáng" : h < 14 ? "Chào buổi trưa" : h < 18 ? "Chào buổi chiều" : "Chào buổi tối";
}
