"""AMA-25: extract stable sections from collected sources.

raw/<slug>.html|pdf  ->  sections/<slug>.jsonl            (metadata, committed)
                     ->  processed/sections/<slug>.jsonl  (section text, git-ignored)
                     ->  processed/extraction_report.csv

A section is the text under one heading (HTML) or one page (PDF). Section IDs are
`<source_id>#sNNNN` in document order. Extraction is deterministic: the same raw file
always gives the same sections, so qrels that point to section IDs stay valid.
"""
from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

from .common import (
    PROCESSED, SECTIONS_META, raw_file, read_registry, sha256_text, slug, write_jsonl, write_registry,
)

MIN_SECTION_CHARS = 40
MIN_DOCUMENT_CHARS = 100  # the official Bosch pages of one error code have about 110 to 170 characters
# Real headings in the corpus are at most ~100 chars; longer "headings" are lead paragraphs that a site
# marks up as <h2> (Điện máy Xanh puts the article intro there) and are kept as body text instead.
MAX_HEADING_CHARS = 120
# Điện máy Xanh numbers headings with <span class="dropcap">2</span>, which would glue "2" onto the heading text.
DROPCAP = re.compile(r'<span class="dropcap"[^>]*>\s*\d+\s*</span>')
HEADINGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5}
BLOCKS = {"p", "div", "li", "ul", "ol", "section", "article", "dd", "dt", "blockquote", "br", "tr", "figcaption"}
SKIP_TAGS = {"script", "style", "noscript", "svg", "button", "nav", "form", "iframe", "select", "footer", "header", "img"}
# Site-specific main-content containers and the page chrome inside them; other HTML goes through trafilatura,
# which drops every heading of some Điện máy Xanh articles.
ROOTS = {
    "www.samsung.com": ("div.su13-help-container", None),
    "www.ifixit.com": ("div#main", "div.resource-box, div.imageBox, div#related-problems"),  # cards, captions, links
    "www.dienmayxanh.com": ("div.contentnews", "div.detail-menu-quickview, div.shortcode-info, div.imgwrap, "
                                               "p.captionnews, p.titleOfImages, div.generate-promotion-products"),
    "mediamart.vn": ("div#news-content", None),
    "sunhouse.com.vn": ("div.noidung", None),  # see BOLD_HEADINGS
    "www.toshiba-lifestyle.com": ("div.tsws-faq-detail-wrapper", None),
    "www.midea.com": ("div.news-contariner-richtext", None),  # the class name is misspelt on the site
}
BOLD_HEADINGS = {"sunhouse.com.vn"}  # sites whose headings are paragraphs set wholly in bold
ITALIC_LINE = re.compile(r"\*[^*].*[^*]\*")  # markdown line set in italics: image captions and sign-offs
MD_ESCAPE = re.compile(r"\\([\\`*_{}\[\]()#+\-.!])")  # trafilatura escapes "1." and "-" at line start
MD_TAG = re.compile(r"</?[a-z][a-z0-9]*>")  # inline tags trafilatura leaves in, e.g. <u>Tip</u>
# Lines without a word (lone bullets, arrows) and lines that are only a link ("Website: https://...", video URLs).
NOISE_LINE = re.compile(r"\W*|[-•●·*\s]*([^:]{1,40}:\s*)?(https?://|www\.)\S+")
DROP_HEADING = re.compile(r"xem thêm|bài viết liên quan|tham khảo thêm|sản phẩm (liên quan|nổi bật)|tạm kết|kết luận|tổng kết"
                          r"|gợi ý (các )?(mẫu|sản phẩm)|muốn mua"
                          r"|sửa chữa hay lên đời|additional resources|related (pages|answers)|^causes$"
                          r"|^links which might be|^have these advices|^book a repair$|^repair hotline$", re.I)  # Bosch
PROMO_LINE = re.compile(r"nhanh tay|mua ngay|đặt mua|xem (thêm|ngay)|tham khảo ngay|tư vấn ngay|đăng ký để nhận|"
                        r"giảm giá|đang kinh doanh|mời bạn tham khảo|tham khảo thêm về dịch vụ|tối ưu trải nghiệm|"
                        r"^(trên đây là|hy vọng|hi vọng|mong rằng)|you're seeing solutions|"
                        r"\bcontributors?\b|^last updated on|^view guide$|^find your parts$|find compatible replacement parts|"
                        r"describe your problem in your own words|^ask fixbot$|^\d+ (minutes?|hours?)\b|^\d{1,2}$|"
                        r"vừa gửi đến bạn|^bài viết (trên đây|cung cấp)|ảnh chụp màn hình (thiết bị )?và menu", re.I)
# Sales words also appear in repair advice ("liên hệ ngay với trung tâm bảo hành"): drop only lines without advice.
SALES_LINE = re.compile(r"giá tốt|khuyến mãi|ưu đãi|liên hệ (ngay|với chúng tôi)|hotline|siêu thị", re.I)
ADVICE = re.compile(r"khắc phục|nguyên nhân|bảo hành|kỹ thuật|sửa chữa|kiểm tra|vệ sinh|xử lý", re.I)


@dataclass
class Section:
    heading_path: list[str]
    lines: list[str] = field(default_factory=list)
    page: int | None = None

    @property
    def text(self) -> str:
        return "\n".join(self.lines).strip()


def norm(text: str) -> str:
    text = unicodedata.normalize("NFC", text).replace("\xa0", " ").replace("\u200b", "").replace("\ufeff", "")
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------- HTML -> events
def html_events(root: Tag):
    """Yield ("h", level, text), ("t", text) and ("row", text) in document order."""
    buf: list[str] = []

    def flush():
        line = re.sub(r" ([,.;:!?)])", r"\1", norm(" ".join(buf)))  # inline tags are joined with spaces
        buf.clear()
        return line

    def rec(node: Tag):
        for ch in node.children:
            if isinstance(ch, Comment):
                continue
            if isinstance(ch, NavigableString):
                buf.append(str(ch))
                continue
            if not isinstance(ch, Tag) or ch.name in SKIP_TAGS:
                continue
            if ch.name in HEADINGS:
                if line := flush():
                    yield ("t", line)
                if text := norm(ch.get_text(" ")):
                    yield ("h", HEADINGS[ch.name], text)
            elif ch.name == "table":
                if line := flush():
                    yield ("t", line)
                for tr in ch.find_all("tr"):
                    cells = [norm(c.get_text(" ")) for c in tr.find_all(["td", "th"])]
                    if any(cells):
                        yield ("row", "| " + " | ".join(cells) + " |")
            else:
                block = ch.name in BLOCKS
                if block and (line := flush()):
                    yield ("t", line)
                if ch.name == "li":
                    buf.append("-")
                yield from rec(ch)
                if block and (line := flush()):
                    yield ("t", line)

    yield from rec(root)
    if line := flush():
        yield ("t", line)


def markdown_events(md: str):
    for raw in md.splitlines():
        line = norm(raw)
        if not line or ITALIC_LINE.fullmatch(line):
            continue
        line = MD_TAG.sub("", MD_ESCAPE.sub(r"\1", line)).replace("**", "")
        if m := re.match(r"^(#{1,6})\s*(.*)$", line):
            yield ("h", len(m.group(1)), norm(m.group(2).replace("*", "")))
        elif line.startswith("|"):
            if not re.fullmatch(r"\|[\s|:-]*\|?", line):  # skip markdown separator rows
                yield ("row", line)
        else:
            yield ("t", line)


def build_sections(events, title: str) -> list[Section]:
    sections = [Section([title])]
    stack: list[tuple[int, str]] = []
    for ev in events:
        if ev[0] == "h" and len(ev[2]) > MAX_HEADING_CHARS:
            ev = ("t", ev[2])
        if ev[0] == "h":
            _, level, text = ev
            if text == title and not stack:
                continue  # the page H1 repeats the document title
            while stack and stack[-1][0] >= level:
                stack.pop()
            if text != title and all(h != text for _, h in stack):  # a repeated heading would break path uniqueness
                stack.append((level, text))
            sections.append(Section([title] + [h for _, h in stack]))
        else:
            line = ev[1]
            if not (NOISE_LINE.fullmatch(line) or PROMO_LINE.search(line) or SALES_LINE.search(line) and not ADVICE.search(line)):
                sections[-1].lines.append(line)
    return [s for s in sections if not any(DROP_HEADING.search(h) for h in s.heading_path[1:])]


def daikin_code_lookup(soup: BeautifulSoup) -> Tag | None:
    """Daikin VN's code lookup has one tab per product line and keeps each code title in div.error-cate-title,
    which trafilatura drops. Only the residential tab is kept (the MVP covers household air conditioners), and
    each code title becomes a heading, so every code is its own section."""
    tab = next((b["data-tab"] for b in soup.select("[data-tab]") if b.get_text(strip=True) == "Dân dụng"), None)
    pane = soup.find(id=tab) if tab else None
    if pane is None:
        return None
    for t in pane.select("div.error-cate-title"):
        t.name = "h3"
    heading = soup.new_tag("h2")
    heading.string = "Mã lỗi điều hòa dân dụng"
    pane.insert(0, heading)
    return pane


def extract_html(path: Path, url: str, title: str) -> tuple[list[Section], str | None]:
    html = DROPCAP.sub("", path.read_text(encoding="utf-8", errors="replace"))
    soup = BeautifulSoup(html, "lxml")
    host = re.sub(r"^https?://([^/]+).*$", r"\1", url)
    if host == "www.daikin.com.vn" and (root := daikin_code_lookup(soup)) is not None:
        return build_sections(html_events(root), title), None
    if host in ROOTS:
        selector, chrome = ROOTS[host]
        root = soup.select_one(selector)
        if root is None:
            return [], "main content container not found"
        for el in root.select(chrome) if chrome else []:
            el.decompose()
        for p in root.find_all("p") if host in BOLD_HEADINGS else []:
            text = norm(p.get_text(" "))
            if 0 < len(text) <= MAX_HEADING_CHARS and text == norm(" ".join(b.get_text(" ") for b in p.find_all(["strong", "b"]))):
                p.name = "h3"
        hint = "video-only page (YouTube sources are pending a team decision)" if root.select("[data-video-type]") \
            else "image-only page (would need OCR, not in scope)"
        return build_sections(html_events(root), title), hint
    import trafilatura  # imported lazily: slow to load

    md = trafilatura.extract(html, output_format="markdown", include_tables=True, include_links=False,
                             include_images=False, favor_precision=True) or ""
    return build_sections(markdown_events(md), title), "no main text found"


def extract_pdf(path: Path, title: str) -> tuple[list[Section], str | None]:
    import pymupdf

    sections = []
    with pymupdf.open(path) as doc:
        for i, page in enumerate(doc, 1):
            sec = Section([title, f"p. {i}"], page=i)
            tables = page.find_tables().tables
            for t in tables:
                for row in t.extract():
                    cells = [norm(c or "") for c in row]
                    if any(cells):
                        sec.lines.append("| " + " | ".join(cells) + " |")
            boxes = [t.bbox for t in tables]
            for x0, y0, x1, y1, text, *_ in page.get_text("blocks", sort=True):
                inside = any(x0 >= b[0] - 1 and y0 >= b[1] - 1 and x1 <= b[2] + 1 and y1 <= b[3] + 1 for b in boxes)
                if not inside and (line := norm(text.replace("\n", " "))):
                    sec.lines.append(line)
            sections.append(sec)
    return sections, "no text layer (scanned PDF would need OCR, not in scope)"


# ---------------------------------------------------------------- classification
def section_type(sec: Section) -> str:
    head = " ".join(sec.heading_path[1:]).lower()
    body = sec.text[:400].lower()
    rows = [line for line in sec.lines if line.startswith("|")]
    code_rows = [r for r in rows if re.match(r"^\|\s*[A-Za-z]{0,3}[\s-]?[0-9A-Za-z]{1,4}\s*\|", r)]
    if re.search(r"mã lỗi|bảng mã|error code|fault code", head) or len(code_rows) >= 3:
        return "error_code_table"
    if re.search(r"an toàn|cảnh báo|nguy hiểm|warning|safety|caution", head):
        return "safety"
    if re.search(r"nguyên nhân|khắc phục|xử lý|sửa|lỗi|sự cố|cause|troubleshoot|problem|fix|failure|not ", head + " " + body[:120]):
        return "troubleshooting"
    if re.search(r"cách|hướng dẫn|vệ sinh|bước|reset|cài đặt|how to|clean|step|replace", head + " " + body[:120]):
        return "procedure"
    if re.search(r"thông số|specification", head):
        return "specification"
    return "other"


# ---------------------------------------------------------------- driver
def run(only: list[str] | None = None) -> int:
    columns, rows = read_registry()
    report, seen_text, problems = [], {}, 0
    for row in rows:
        sid = row["source_id"]
        if only and sid not in only:
            continue
        if row["status"] not in ("collected", "ingested"):
            continue
        path = raw_file(sid)
        if path is None:
            print(f"MISSING raw file for {sid}")
            problems += 1
            continue
        if path.suffix == ".pdf":
            secs, empty_reason = extract_pdf(path, row["title"])
        else:
            secs, empty_reason = extract_html(path, row["url"], row["title"])

        meta, texts, dup_in_doc, n = [], [], 0, 0
        doc_hashes = set()
        for sec in secs:
            text = sec.text
            if len(text) < MIN_SECTION_CHARS or ("\n" not in text and text.endswith(":")):
                continue  # too short, or only a lead-in ("Dưới đây là các nguyên nhân:") to the next headings
            h = sha256_text(text)
            if h in doc_hashes:
                dup_in_doc += 1
                continue
            doc_hashes.add(h)
            n += 1
            section_id = f"{sid}#s{n:04d}"
            rec = {"section_id": section_id, "document_id": sid, "order": n, "heading_path": sec.heading_path,
                   "section_type": section_type(sec), "language": row["language"], "char_count": len(text),
                   "text_sha256": h}
            if sec.page:
                rec.update(page_start=sec.page, page_end=sec.page)
            meta.append(rec)
            texts.append({"section_id": section_id, "text": text})
            seen_text.setdefault(h, []).append(section_id)

        total = sum(len(t["text"]) for t in texts)
        name = slug(sid) + ".jsonl"
        if total < MIN_DOCUMENT_CHARS:
            row.update(status="excluded", excluded_reason=empty_reason or "too little text")
            (SECTIONS_META / name).unlink(missing_ok=True)
            (PROCESSED / "sections" / name).unlink(missing_ok=True)
            status = "excluded"
        else:
            write_jsonl(SECTIONS_META / name, meta)
            write_jsonl(PROCESSED / "sections" / name, texts)
            row["status"] = "ingested"
            status = "ingested"
        tables = sum(1 for t in texts for line in t["text"].splitlines() if line.startswith("|"))
        report.append({"source_id": sid, "status": status, "sections": len(meta), "chars": total, "table_rows": tables,
                       "error_code_sections": sum(m["section_type"] == "error_code_table" for m in meta),
                       "duplicates_in_document": dup_in_doc, "note": "" if status == "ingested" else row["excluded_reason"]})

    cross = {h: ids for h, ids in seen_text.items() if len({i.split("#")[0] for i in ids}) > 1}
    for r in report:
        r["duplicates_across_documents"] = sum(1 for ids in cross.values() for i in ids if i.startswith(r["source_id"] + "#"))
    write_registry(columns, rows)
    PROCESSED.mkdir(exist_ok=True)
    with (PROCESSED / "extraction_report.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(report[0]) if report else ["source_id"])
        w.writeheader()
        w.writerows(report)
    ing = [r for r in report if r["status"] == "ingested"]
    print(f"ingested {len(ing)} sources, {sum(r['sections'] for r in ing)} sections, "
          f"{sum(r['chars'] for r in ing):,} chars; excluded {len(report) - len(ing)}; "
          f"cross-document duplicate sections {sum(len(v) for v in cross.values())}")
    for r in report:
        if r["status"] == "excluded":
            print(f"  excluded {r['source_id']}: {r['note']}")
    return problems

