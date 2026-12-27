import pytest
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib import TTFont
from sample_fonts import make_japanese_font, make_latin_font, make_symbol_font

from plejet_jp.glyph_sources.base import CellMetrics, GlyphSourceError
from plejet_jp.glyph_sources.japanese import JapaneseSource
from plejet_jp.glyph_sources.latin import LatinSource, make_latin_base
from plejet_jp.glyph_sources.symbols import make_symbol_sources
from plejet_jp.glyph_sources.visible_space import VisibleSpaceSource

CELL = CellMetrics(half=540, full=1080, ascent=1020, descent=-300)
KEEP_HEIGHT = (range(0x2580, 0x25A0),)
EXCLUDED = frozenset({0xFF5B})
# 1:2で縮めたあとの、欧文の大文字の高さ
CAP_HEIGHT = 657


def box(outline: object) -> tuple[int, ...]:
    return tuple(getattr(outline, side) for side in ("xMin", "yMin", "xMax", "yMax"))


@pytest.fixture
def latin_base() -> TTFont:
    return make_latin_base(make_latin_font(), 0.9, KEEP_HEIGHT)


def test_latin_glyphs_are_scaled_into_the_half_cell(latin_base: TTFont) -> None:
    source = LatinSource(latin_base, CELL, EXCLUDED)

    assert box(source.glyph(ord("a")).outline) == (90, 0, 450, 495)
    assert source.glyph(ord("a")).advance == 540
    assert source.glyph(0x0301).advance == 0
    assert box(source.glyph(0x0301).outline) == (-360, 540, -180, 720)


def test_kept_characters_are_scaled_only_horizontally(latin_base: TTFont) -> None:
    source = LatinSource(latin_base, CELL, EXCLUDED)

    assert box(source.glyph(ord("█")).outline) == (0, -300, 540, 1020)


def test_components_are_flattened(latin_base: TTFont) -> None:
    outline = LatinSource(latin_base, CELL, EXCLUDED).glyph(ord("á")).outline

    assert outline.numberOfContours == 2
    assert box(outline) == (90, 0, 450, 725)


def test_excluded_characters_are_left_to_other_sources(latin_base: TTFont) -> None:
    source = LatinSource(latin_base, CELL, EXCLUDED)

    assert 0xFF5B not in source.codepoints()
    assert ord("a") in source.codepoints()


def test_base_keeps_the_em_and_drops_hinting(latin_base: TTFont) -> None:
    assert latin_base["head"].unitsPerEm == 1000
    assert latin_base["head"].flags == 0b11
    assert not {"fpgm", "prep", "cvt "} & set(latin_base.keys())
    assert latin_base["glyf"]["a"].program.getBytecode() == b""


def test_mark_positions_are_scaled(latin_base: TTFont) -> None:
    subtable = latin_base["GPOS"].table.LookupList.Lookup[0].SubTable[0]

    anchor = subtable.BaseArray.BaseRecord[0].BaseAnchor[0]
    assert (anchor.XCoordinate, anchor.YCoordinate) == (270, 540)


def test_latin_width_must_match_the_cell() -> None:
    base = make_latin_base(make_latin_font(), 1.0, KEEP_HEIGHT)

    with pytest.raises(GlyphSourceError, match="半角と一致しません"):
        LatinSource(base, CELL, EXCLUDED).glyph(ord("a"))


@pytest.mark.parametrize(
    ("codepoint", "advance", "expected"),
    [
        # 全角は大きさを変えずに中央へ
        (0x3042, 1080, (140, -50, 940, 800)),
        (0xFF5B, 1080, (640, -80, 980, 840)),
        # 半角は、収まる字は中央へ、収まらない字は縮める
        (0xFF71, 540, (50, -30, 470, 730)),
        (0x2011, 540, (120, 200, 420, 280)),
        (0x0250, 540, (30, 0, 510, 440)),
        (0x029D, 540, (20, -200, 390, 700)),
        # 結合文字は、直前の半角（-540〜0）か全角（-1080〜0）に重ねる
        (0x0305, 0, (-520, 880, -20, 950)),
        (0x20DD, 0, (-1000, -80, -80, 840)),
        (0x3099, 0, (-345, 590, -85, 836)),
        # 2字をつなぐ弧は、2字の境目（x = 0）を中心に置く
        (0x0361, 0, (-290, 728, 290, 880)),
    ],
)
def test_japanese_placement(codepoint: int, advance: int, expected: tuple[int, ...]) -> None:
    source = JapaneseSource(make_japanese_font(), CELL, frozenset({0x2011, 0x2002}), CAP_HEIGHT)

    placed = source.glyph(codepoint)

    assert placed.advance == advance
    assert box(placed.outline) == expected


def test_joining_mark_is_lifted_above_tall_letters() -> None:
    source = JapaneseSource(make_japanese_font(), CELL, frozenset(), cap_height=730)

    # 下端は、大文字の高さより30上。形と左右の位置は変えない
    assert box(source.glyph(0x0361).outline) == (-290, 760, 290, 912)


def test_japanese_blank_glyphs_keep_the_width() -> None:
    source = JapaneseSource(make_japanese_font(), CELL, frozenset({0x2011, 0x2002}), CAP_HEIGHT)

    assert source.glyph(0x2002).advance == 540
    assert source.glyph(0x2002).outline.numberOfContours == 0


def test_ideographic_space_is_visible_and_centered() -> None:
    source = VisibleSpaceSource(CELL)

    placed = source.glyph(0x3000)

    assert source.codepoints() == {0x3000}
    assert placed.advance == 1080
    assert placed.outline.numberOfContours == 4
    assert placed.outline.xMin == 1080 - placed.outline.xMax > 0
    pen = AreaPen()
    placed.outline.draw(pen, None)
    # 4つの輪郭がどれも時計回り（面積が負）なら、合計は印の面積の和になる
    assert pen.value == -4 * (170 * 40 + 130 * 40)


def test_symbols_are_split_by_priority() -> None:
    private_use, others = make_symbol_sources(make_symbol_font(), CELL)

    assert {0xE0A0, 0xEC03, 0xF015} <= private_use.codepoints()
    assert others.codepoints() == {ord("→"), 0x2630}


@pytest.mark.parametrize(
    ("codepoint", "expected"),
    [
        # Powerline系は、セルと行いっぱいに伸ばし、枠をはみ出していた側だけ隣に重ねる
        (0xE0B0, (-30, -300, 540, 1020)),
        (0xE0B1, (0, -300, 540, 1020)),
        (0xE0B2, (0, -300, 570, 1020)),
        (0xE0C1, (0, -300, 540, 1020)),
        # アイコンは、枠の幅を半角の1.5倍（810）にする。セルに収まる字は中央に置く
        (0xF015, (0, -45, 810, 765)),
        (0xE0A0, (108, -45, 432, 765)),
        # 枠の中で片側に寄った字は、寄ったまま
        (0xE394, (405, -45, 810, 765)),
        # 枠より大きい字は、上限まで縮める
        (0xE74D, (0, 90, 810, 630)),
        # プログレスバーとスピナーは、枠を1マスに合わせる
        (0xEE04, (-27, 125, 567, 595)),
        (0xEE07, (270, 225, 540, 630)),
    ],
)
def test_symbol_placement(codepoint: int, expected: tuple[int, ...]) -> None:
    private_use, _ = make_symbol_sources(make_symbol_font(), CELL)

    placed = private_use.glyph(codepoint)

    assert placed.advance == 540
    assert box(placed.outline) == expected


def test_blank_symbols_keep_the_width() -> None:
    private_use, _ = make_symbol_sources(make_symbol_font(), CELL)

    assert private_use.glyph(0xEC03).advance == 540
    assert private_use.glyph(0xEC03).outline.numberOfContours == 0
