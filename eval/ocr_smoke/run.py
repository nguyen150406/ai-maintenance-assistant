"""OCR candidate smoke test (AMA-26, M03.1). Not a formal evaluation: that is AMA-53 on the frozen test split.

Runs each engine on the same CC-licensed web photos (items.jsonl) and checks whether the key strings were read.

Usage (from the repo root):
    python -m venv --system-site-packages eval/ocr_smoke/.venv
    eval/ocr_smoke/.venv/Scripts/python -m pip install paddlepaddle paddleocr easyocr
    eval/ocr_smoke/.venv/Scripts/python eval/ocr_smoke/run.py paddle easyocr vlm

Images are downloaded to eval/cache/ocr_smoke/ (git-ignored) and never committed.
The groq engine needs GROQ_API_KEY in the environment or in .env, and sends the images to Groq.
The vlm engine runs a small open VLM locally (free, no key; first run downloads ~4.5 GB from Hugging Face).
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / "eval" / "cache" / "ocr_smoke"
OUT = ROOT / "eval" / "results" / "ocr_smoke"
GROQ_MODEL = os.environ.get("GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct")
VLM_MODEL = os.environ.get("VLM_MODEL", "Qwen/Qwen2-VL-2B-Instruct")  # Apache-2.0, runs locally for free
PROMPT = ("Transcribe every piece of visible text in this photo exactly as shown, one text region per line. "
          "Include digits on LED/LCD displays. Do not guess characters you cannot see. Output only the text.")


def norm(s: str) -> str:
    # shortcut: ':' '.' and spaces are dropped, so "3.36" counts as "3:36"; the real scorer belongs to AMA-53
    return re.sub(r"[^0-9A-Z]", "", s.upper())


def fetch(item: dict) -> Path:
    path = CACHE / f"{item['id']}.jpg"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(item["url"], headers={"User-Agent": "ocr-smoke-test/0.1"})
        path.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    return path


def paddle_engine():
    from paddleocr import PaddleOCR
    ocr = PaddleOCR(use_doc_orientation_classify=False, use_doc_unwarping=False,
                    use_textline_orientation=False, lang="en",
                    enable_mkldnn=False)  # paddle 3.3 on Windows crashes in oneDNN (ConvertPirAttribute2RuntimeAttribute)
    return lambda p: list(ocr.predict(str(p))[0]["rec_texts"])


def easyocr_engine():
    import easyocr
    reader = easyocr.Reader(["en"], gpu=True, verbose=False)
    return lambda p: reader.readtext(str(p), detail=0)


def groq_engine():
    key = os.environ.get("GROQ_API_KEY") or next(
        (line.split("=", 1)[1].strip() for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines()
         if line.startswith("GROQ_API_KEY=")), "")
    if not key:
        sys.exit("GROQ_API_KEY is not set (environment or .env)")

    def run(p: Path) -> list[str]:
        image = base64.b64encode(p.read_bytes()).decode()
        body = {"model": GROQ_MODEL, "temperature": 0, "max_completion_tokens": 400, "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image}"}}]}]}
        req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                              "User-Agent": "ocr-smoke-test/0.1"})
        reply = json.load(urllib.request.urlopen(req, timeout=120))
        return reply["choices"][0]["message"]["content"].splitlines()
    return run


def vlm_engine():
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor
    # shortcut: max_pixels caps the VLM's own input size so CPU runs stay in minutes; lift it on a GPU
    processor = AutoProcessor.from_pretrained(VLM_MODEL, max_pixels=1024 * 28 * 28)
    model = AutoModelForImageTextToText.from_pretrained(VLM_MODEL, dtype=torch.float32)

    def run(p: Path) -> list[str]:
        messages = [{"role": "user", "content": [{"type": "image", "path": str(p)}, {"type": "text", "text": PROMPT}]}]
        inputs = processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=True,
                                               return_dict=True, return_tensors="pt")
        with torch.inference_mode():
            out = model.generate(**inputs, max_new_tokens=200, do_sample=False)
        return processor.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).splitlines()
    return run


ENGINES = {"paddle": paddle_engine, "easyocr": easyocr_engine, "groq": groq_engine, "vlm": vlm_engine}


def main(names: list[str]) -> None:
    items = [json.loads(line) for line in (HERE / "items.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    paths = {it["id"]: fetch(it) for it in items}
    OUT.mkdir(parents=True, exist_ok=True)
    rows_file = OUT / "summary.json"  # engines run separately keep their rows
    rows = json.loads(rows_file.read_text(encoding="utf-8")) if rows_file.exists() else {}
    for name in names:
        t0 = time.perf_counter()
        engine = ENGINES[name]()
        load_s = time.perf_counter() - t0
        engine(paths[items[0]["id"]])  # warm-up, not timed
        hits = total = full = 0
        times = []
        with (OUT / f"{name}.jsonl").open("w", encoding="utf-8") as f:
            for it in items:
                t = time.perf_counter()
                try:
                    lines, error = engine(paths[it["id"]]), None
                except Exception as e:  # one failing image must not stop the run
                    lines, error = [], f"{type(e).__name__}: {e}"
                times.append(time.perf_counter() - t)
                text = norm(" ".join(lines))
                found = [tg for tg in it["targets"] if norm(tg) in text]
                hits, total, full = hits + len(found), total + len(it["targets"]), full + (len(found) == len(it["targets"]))
                f.write(json.dumps({"id": it["id"], "targets": it["targets"], "found": found, "lines": lines,
                                    "error": error, "seconds": round(times[-1], 3)}, ensure_ascii=False) + "\n")
        model = {"groq": GROQ_MODEL, "vlm": VLM_MODEL}.get(name, name)
        rows[name] = (f"| {model} | {hits}/{total} ({hits / total:.0%}) | {full}/{len(items)} | "
                      f"{sorted(times)[len(times) // 2]:.2f} s | {load_s:.0f} s |")
        print(rows[name], flush=True)
        rows_file.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    header = "| Engine | Key strings read | Images fully read | Median time / image | Load time |\n|---|---|---|---|---|\n"
    (OUT / "summary.md").write_text(header + "\n".join(rows.values()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or ["paddle", "easyocr"])
