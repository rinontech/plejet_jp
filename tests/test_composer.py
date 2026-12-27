import io

import pytest
from fontTools.ttLib import TTFont
from sample_fonts import make_latin_font, rectangles

from plejet_jp.composer import CompositionError, compose
from plejet_jp.glyph_sources.base import CellMetrics, GlyphSource, PlacedGlyph
from plejet_jp.glyph_sources.latin import LatinSource, make_latin_base

CELL = CellMetrics(half=600, full=1000, ascent=1020, descent=-300)


class StubSource:
    """決まった四角形を返す供給元。"""

    def __init__(self, characters: str, advance: int, x_min: int = 10) -> None:
        self._characters = characters
        self._advance = advance
        self._x_min = x_min

    def codepoints(self) -> frozenset[int]:
        return frozenset(map(ord, self._characters))

    def glyph(self, codepoint: int) -> PlacedGlyph:
        outline = rectangles((self._x_min, 0, self._x_min + 80, 100))
        outline.recalcBounds(None)
        return PlacedGlyph(outline, self._advance)


def reloaded(font: TTFont) -> TTFont:
    buffer = io.BytesIO()
    font.save(buffer)
    buffer.seek(0)
    return TTFont(buffer)


@pytest.fixture
def composed() -> TTFont:
    base = make_latin_base(make_latin_font(), 1.0, ())
    latin = LatinSource(base, CELL, frozenset({ord("｛")}))
    sources: list[GlyphSource] = [
        StubSource("=", 600, x_min=20),
        latin,
        StubSource("a｛漢\U00020b9f", 1000),
        StubSource("\u3099", 0, x_min=-400),
    ]
    return reloaded(compose(base, sources))


def test_the_first_source_wins(composed: TTFont) -> None:
    characters = composed.getBestCmap()
    widths = composed["hmtx"]

    assert characters[ord("a")] == "a"
    assert composed["glyf"][characters[ord("=")]].xMin == 20
    assert widths[characters[ord("｛")]] == (1000, 10)
    assert widths[characters[ord("漢")]] == (1000, 10)


def test_every_character_table_is_updated(composed: TTFont) -> None:
    for table in composed["cmap"].tables:
        assert ord("漢") in table.cmap
        assert (0x20B9F in table.cmap) == (table.format == 12)


def test_replaced_and_unreachable_glyphs_are_removed(composed: TTFont) -> None:
    names = composed.getGlyphOrder()

    assert "unused" not in names
    # 置き換えた「｛」の元の字形は、どこからも使われない
    assert "uniFF5B" not in names
    # 機能からたどれる異体字は残る
    assert {"a.ss01", "zero.zero"} <= set(names)


def test_combining_characters_are_registered_as_marks(composed: TTFont) -> None:
    classes = composed["GDEF"].table.GlyphClassDef.classDefs

    assert classes[composed.getBestCmap()[0x3099]] == 3
    assert classes["acutecomb"] == 3
    assert composed.getBestCmap()[ord("漢")] not in classes


def test_feature_names_survive(composed: TTFont) -> None:
    assert "Alternate a" in {str(record) for record in composed["name"].names}


def test_characters_without_a_source_are_dropped() -> None:
    composed = compose(make_latin_base(make_latin_font(), 1.0, ()), [StubSource("c", 600)])

    assert set(composed.getBestCmap()) == {ord("c")}


def test_too_many_glyphs_stop(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("plejet_jp.composer.MAX_GLYPHS", 10)

    with pytest.raises(CompositionError, match="10個を超えています"):
        compose(make_latin_base(make_latin_font(), 1.0, ()), [StubSource("漢", 1000)])
