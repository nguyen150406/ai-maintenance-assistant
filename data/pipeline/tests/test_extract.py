from pipeline.extract import build_sections, extract_html, extract_pdf, markdown_events, section_type

SAMSUNG = "https://www.samsung.com/vn/support/x/"
HTML = """<html><body><header>menu</header><div class="su13-help-container">
<h1>Máy giặt báo lỗi</h1>
<p>Giới thiệu   ngắn
về lỗi.</p>
<h2>Bảng mã lỗi</h2>
<table><tr><th>Mã</th><th>Ý nghĩa</th></tr>
<tr><td>4C</td><td>Không cấp nước</td></tr><tr><td>5C</td><td>Không xả nước</td></tr>
<tr><td>UE</td><td>Mất cân bằng</td></tr></table>
<h2>Cách khắc phục</h2><ul><li>Mở van nước.</li><li>Vệ sinh lưới lọc.</li></ul>
<p>Tư vấn ngay</p>
<h2>Bài viết liên quan</h2><p>Link khác</p>
</div></body></html>"""


def test_html_sections_tables_and_boilerplate(tmp_path):
    f = tmp_path / "a.html"
    f.write_text(HTML, encoding="utf-8")
    secs, _ = extract_html(f, SAMSUNG, "Máy giặt báo lỗi")
    paths = [s.heading_path for s in secs]
    assert paths == [["Máy giặt báo lỗi"], ["Máy giặt báo lỗi", "Bảng mã lỗi"], ["Máy giặt báo lỗi", "Cách khắc phục"]]
    assert secs[0].text == "Giới thiệu ngắn về lỗi."  # whitespace collapsed, header skipped
    assert "| 4C | Không cấp nước |" in secs[1].lines  # each table row kept whole
    assert section_type(secs[1]) == "error_code_table"
    assert "Tư vấn ngay" not in secs[2].text and "- Mở van nước." in secs[2].lines
    # same input -> same sections (section IDs depend on it)
    assert [s.text for s in extract_html(f, SAMSUNG, "Máy giặt báo lỗi")[0]] == [s.text for s in secs]


def test_missing_container_and_video_hint(tmp_path):
    f = tmp_path / "b.html"
    f.write_text("<div>nothing</div>", encoding="utf-8")
    assert extract_html(f, SAMSUNG, "t") == ([], "main content container not found")
    f.write_text('<div class="su13-help-container"><div data-video-type="youtube"></div></div>', encoding="utf-8")
    secs, hint = extract_html(f, SAMSUNG, "t")
    assert "video-only" in hint and all(not s.text for s in secs)


def test_pdf_one_section_per_page(tmp_path):
    import pymupdf

    f = tmp_path / "c.pdf"
    doc = pymupdf.open()
    for text in ("Error code E1: sensor fault", "Safety: unplug before cleaning"):
        doc.new_page().insert_text((72, 72), text)
    doc.save(f)
    secs, _ = extract_pdf(f, "Manual")
    assert [s.heading_path for s in secs] == [["Manual", "p. 1"], ["Manual", "p. 2"]]
    assert secs[0].page == 1 and "E1: sensor fault" in secs[0].text


def test_lead_paragraph_in_heading_is_text_and_dropcap_removed(tmp_path):
    intro = "Máy giặt nhà bạn đột nhiên ngừng hoạt động và hiển thị mã lỗi lạ trên màn hình? " * 2
    f = tmp_path / "d.html"
    f.write_text(f'<div class="su13-help-container"><h2>{intro}</h2><h3><span class="dropcap" data-crown="">2</span>'
                 "Bảng mã lỗi</h3><p>4C: không cấp nước, kiểm tra van.</p></div>", encoding="utf-8")
    secs, _ = extract_html(f, SAMSUNG, "Mã lỗi máy giặt")
    assert [s.heading_path for s in secs] == [["Mã lỗi máy giặt"], ["Mã lỗi máy giặt", "Bảng mã lỗi"]]
    assert secs[0].text == intro.strip()


def test_markdown_cleanup_and_promo_keeps_advice():
    md = ("## Lỗi E1\n*Ảnh minh họa lưới lọc*\n1\\. Tắt máy.\n| **Mã** | **Ý nghĩa** |\n|---|---|\n| **E1** | Lỗi cảm biến |\n"
          "Cách khắc phục: liên hệ ngay với trung tâm bảo hành.\nNhanh tay đặt mua máy giặt giá tốt!\n"
          "Siêu thị đang có ưu đãi lớn.\nHy vọng bài viết hữu ích.\n<u>Tip</u>: rút\u200b điện.\n·\n"
          "- Website: https://www.example.com/vn/\nhttps://www.youtube.com/watch?v=abc")
    secs = build_sections(markdown_events(md), "Mã lỗi")
    assert secs[1].lines == ["1. Tắt máy.", "| Mã | Ý nghĩa |", "| E1 | Lỗi cảm biến |",
                             "Cách khắc phục: liên hệ ngay với trung tâm bảo hành.", "Tip: rút điện."]


def test_daikin_lookup_keeps_residential_tab_with_code_headings(tmp_path):
    f = tmp_path / "e.html"
    f.write_text('<button data-tab="c1">VRV</button><button data-tab="c2">Dân dụng</button>'
                 '<div id="c1"><div class="error-cate-title">U4 - Lỗi VRV</div><ul><li>dây truyền thông VRV</li></ul></div>'
                 '<div id="c2"><div class="error-cate-title">U4 - Lỗi truyền tín hiệu</div>'
                 '<ul><li>Dây nối dàn nóng và dàn lạnh bị lỗi</li><li>bo mạch bị lỗi</li></ul></div>', encoding="utf-8")
    secs, _ = extract_html(f, "https://www.daikin.com.vn/tra-cuu-ma-loi", "Mã lỗi Daikin")
    assert [s.heading_path for s in secs if s.text] == [["Mã lỗi Daikin", "Mã lỗi điều hòa dân dụng", "U4 - Lỗi truyền tín hiệu"]]
    assert "- bo mạch bị lỗi" in secs[-1].lines


def test_bold_paragraphs_are_headings_on_the_sites_that_use_them(tmp_path):
    f = tmp_path / "d.html"
    f.write_text("""<div class="noidung"><p>Bếp từ báo lỗi E0 khi mặt bếp không có nồi phù hợp ở trên.</p>
<p><strong>1. Lỗi E0</strong></p><p>Đặt nồi đáy từ vào giữa vùng nấu rồi <b>bật lại</b> bếp và chờ vài giây.</p></div>""",
                 encoding="utf-8")
    secs, _ = extract_html(f, "https://sunhouse.com.vn/x", "Mã lỗi")
    assert [s.heading_path for s in secs] == [["Mã lỗi"], ["Mã lỗi", "1. Lỗi E0"]]  # part of a line in bold is no heading
    f.write_text(f.read_text(encoding="utf-8").replace("noidung", "contentnews"), encoding="utf-8")
    assert len(extract_html(f, "https://www.dienmayxanh.com/x", "Mã lỗi")[0]) == 1  # other sites: unchanged
