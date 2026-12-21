"""clean_image: EXIF rotation applied, metadata gone, photo shrunk to what the OCR model reads."""

from __future__ import annotations

import io
import math
import random

import pytest
from PIL import Image

from app.modules.sessions.service import _IMAGE_TYPES, JPEG, clean_image

PNG_KIND = _IMAGE_TYPES[b"\x89PNG\r\n\x1a\n"]


def _jpeg(size: tuple[int, int], orientation: int | None = None, mode: str = "RGB") -> bytes:
    img = Image.new(mode, size, "white")
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"  # Make
    exif[0x8825] = {2: (10.0, 46.0, 0.0)}  # GPS latitude
    if orientation:
        exif[0x0112] = orientation
    out = io.BytesIO()
    img.save(out, "JPEG", exif=exif)
    return out.getvalue()


def _open(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data))


def test_exif_is_applied_then_removed():
    raw = _jpeg((40, 20), orientation=6)  # stored landscape, shown rotated 90°
    assert _open(raw).getexif()  # the input does carry EXIF
    data, kind = clean_image(raw, JPEG)
    img = _open(data)
    assert kind == JPEG and img.format == "JPEG" and img.size == (20, 40)
    assert not img.getexif() and "exif" not in img.info


def test_large_photo_is_shrunk_to_what_the_model_reads():
    w, h = 4000, 3000  # a 12 MP phone photo
    data, _ = clean_image(_jpeg((w, h)), JPEG)
    cw, ch = _open(data).size
    assert max(cw, ch) <= 2576 and math.ceil(cw / 28) * math.ceil(ch / 28) <= 4784
    assert abs(cw / ch - w / h) < 0.01 and len(data) <= 3_750_000


def test_small_png_stays_png_and_cmyk_jpeg_becomes_rgb():
    out = io.BytesIO()
    Image.new("RGBA", (30, 10), (255, 0, 0, 128)).save(out, "PNG")
    data, kind = clean_image(out.getvalue(), PNG_KIND)
    assert kind == PNG_KIND and _open(data).size == (30, 10)
    data, kind = clean_image(_jpeg((30, 10), mode="CMYK"), JPEG)
    assert kind == JPEG and _open(data).mode == "RGB"


def test_large_png_photo_falls_back_to_jpeg():
    noise = Image.frombytes("RGB", (2000, 1500), random.Random(0).randbytes(2000 * 1500 * 3))
    out = io.BytesIO()
    noise.save(out, "PNG")
    data, kind = clean_image(out.getvalue(), PNG_KIND)
    assert kind == JPEG and _open(data).format == "JPEG" and len(data) <= 3_750_000


def test_broken_image_raises_value_error():
    with pytest.raises(ValueError):
        clean_image(b"\xff\xd8\xff" + b"\0" * 64, JPEG)
