import io

import pytest
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from sample_fonts import make_latin_font

from plejet_jp.composer import UnusedRemoval
from plejet_jp.features import DiscretionaryLigatures, FeatureError, NoLigatures


def shape(
    font: TTFont, text: str, features: dict[str, bool] | None = None, language: str = "en"
) -> list[str]:
    buffer = io.BytesIO()
    font.save(buffer)
    hb_font = hb.Font(hb.Face(buffer.getvalue()))
    run = hb.Buffer()
    run.add_str(text)
    run.guess_segment_properties()
    run.script = "Latn"
    run.language = language
    hb.shape(hb_font, run, features or {})
    return [hb_font.glyph_to_string(info.codepoint) for info in run.glyph_infos]


def test_ligatures_need_dlig() -> None:
    before = make_latin_font()
    after = DiscretionaryLigatures().apply(make_latin_font())

    assert shape(before, "=>") == ["equal_greater.liga"]
    assert shape(after, "=>") == ["equal", "greater"]
    assert shape(after, "=>", {"calt": True}) == ["equal", "greater"]
    assert shape(after, "=>", {"dlig": True}) == ["equal_greater.liga"]


@pytest.mark.parametrize("language", ["en", "tr"])
def test_other_features_keep_working(language: str) -> None:
    font = DiscretionaryLigatures().apply(make_latin_font())

    assert shape(font, "0a", {"zero": True}, language) == ["zero.zero", "a"]
    assert shape(font, "0a", {"ss01": True}, language) == ["zero", "a.ss01"]


def test_features_stay_in_tag_order() -> None:
    font = DiscretionaryLigatures().apply(make_latin_font())

    tags = [record.FeatureTag for record in font["GSUB"].table.FeatureList.FeatureRecord]
    assert tags == sorted(tags)
    assert "calt" not in tags


def test_a_font_without_ligatures_stops() -> None:
    font = DiscretionaryLigatures().apply(make_latin_font())

    with pytest.raises(FeatureError):
        DiscretionaryLigatures().apply(font)


@pytest.mark.parametrize("language", ["en", "tr"])
def test_no_ligatures_removes_only_calt(language: str) -> None:
    font = NoLigatures().apply(make_latin_font())

    for features in ({}, {"calt": True}, {"dlig": True}):
        assert shape(font, "=>", features, language) == ["equal", "greater"]
    assert shape(font, "0a", {"zero": True}, language) == ["zero.zero", "a"]
    assert shape(font, "0a", {"ss01": True}, language) == ["zero", "a.ss01"]


def test_unreachable_ligature_glyphs_are_removed() -> None:
    font = UnusedRemoval().apply(NoLigatures().apply(make_latin_font()))

    assert "equal_greater.liga" not in font.getGlyphOrder()
    assert {"zero.zero", "a.ss01"} <= set(font.getGlyphOrder())


def test_removing_ligatures_needs_calt() -> None:
    font = NoLigatures().apply(make_latin_font())

    with pytest.raises(FeatureError):
        NoLigatures().apply(font)
