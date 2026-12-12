import pytest

from pipeline.analyze import analyzer, fold, normalize, unaccented_vietnamese

CODES = ["E21", "5C", "4C", "F-07", "WM-1234", "U11", "dE", "WW90T554DAW/SV", "RAS-H10Z1KCVG-V"]


@pytest.mark.parametrize("spec", ["syllable", "syllable+fold", "word+fold+stop"])
@pytest.mark.parametrize("code", CODES)
def test_error_codes_and_model_numbers_are_never_split(spec, code):
    terms = analyzer(spec)(f"Máy giặt báo lỗi {code}, xem tem {code}.")
    whole = code.lower().replace("-", "").replace("/", "")
    assert whole in terms
    assert not {"f", "07", "wm", "1234", "sv", "v"} & set(terms)  # no fragment of a joined code


def test_same_code_matches_with_or_without_separator():
    a = analyzer("syllable")
    assert "f07" in a("lỗi F07") and "f07" in a("lỗi F-07") and "ww90t554daw" in a("model WW90T554DAW/SV")


def test_number_ranges_are_not_joined():
    assert analyzer("syllable")("đợi 2-3 phút") == ["đợi", "2", "3", "phút"]


def test_tone_placement_and_folding():
    assert normalize("Điều hoà khoẻ, thuỷ tinh, quý") == "điều hòa khỏe, thủy tinh, quý"
    assert fold("điều hòa không vắt") == "dieu hoa khong vat"
    a = analyzer("syllable+fold")
    assert set(a("may giat khong vat")) <= set(a("Máy giặt không vắt"))  # typed without diacritics still matches


def test_word_segmentation_and_stopwords():
    terms = analyzer("word+stop")("Máy giặt của tôi không vắt và kêu to")
    assert "máy_giặt" in terms and "không" in terms and "của" not in terms and "và" not in terms


def test_v1_baseline_is_unchanged():
    assert analyzer("v1")("Lỗi F-07 điều hoà") == ["lỗi", "f", "07", "điều", "hoà"]


def test_unknown_spec():
    with pytest.raises(ValueError):
        analyzer("syllable+stem")


def test_unaccented_vietnamese_is_told_from_english_and_codes():
    assert unaccented_vietnamese("may giat lg bao OE")
    assert unaccented_vietnamese("tivi samsung ko vao dc netflix, cu bao loi hoai")
    assert not unaccented_vietnamese("máy giặt lg báo OE")  # has diacritics already
    assert not unaccented_vietnamese("the side of my fridge is really hot to the touch, is it about to die")
    assert not unaccented_vietnamese("loi E4")  # a code and one word: nothing to restore
