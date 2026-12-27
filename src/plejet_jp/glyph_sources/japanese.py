"""和文（IBM Plex Sans JP）の供給元。"""

from collections.abc import Set

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

from plejet_jp.glyph_sources.base import (
    CellMetrics,
    GlyphSourceError,
    PlacedGlyph,
    flattened,
    transformed,
)
from plejet_jp.widths import WidthClass, japanese_width

UNITS_PER_EM = 1000
# 縮めて半角に収める字の、左右に残す余白
SIDE_MARGIN = 30
# 濁点と半濁点。元の字形はセルの左上にあるので、直前の仮名の右上へ移す
VOICED_MARKS = frozenset({0x3099, 0x309A})
# 囲みの円と四角。全角の字を囲む
ENCLOSING_MARKS = frozenset({0x20DD, 0x20DE})
# 2字をつなぐ弧。直前の字と次の字の境目を中心に置く
JOINING_MARKS = frozenset({0x0361})
# 弧の下端と、欧文の大文字や背の高い字の上端との間に空ける高さ
JOINING_GAP = 30


class JapaneseSource:
    def __init__(
        self, font: TTFont, cell: CellMetrics, half_width: Set[int], cap_height: int
    ) -> None:
        """half_widthは、例外として半角にする文字。cap_heightは、欧文の大文字の高さ。"""
        if font["head"].unitsPerEm != UNITS_PER_EM:
            raise GlyphSourceError(f"和文のフォントの1emが{UNITS_PER_EM}ではありません")
        self._font = font
        self._cell = cell
        self._half_width = half_width
        self._cap_height = cap_height
        self._names: dict[int, str] = font.getBestCmap()

    def codepoints(self) -> frozenset[int]:
        return frozenset(self._names)

    def glyph(self, codepoint: int) -> PlacedGlyph:
        name = self._names[codepoint]
        outline = flattened(self._font, name)
        advance: int = self._font["hmtx"][name][0]
        match japanese_width(codepoint, self._half_width):
            case WidthClass.FULL:
                full = self._cell.full
                return PlacedGlyph(transformed(outline, dx=(full - advance) / 2), full)
            case WidthClass.HALF:
                return PlacedGlyph(_fit(outline, advance, self._cell.half), self._cell.half)
            case WidthClass.ZERO:
                return PlacedGlyph(self._over_previous(codepoint, outline, advance), 0)

    def _over_previous(self, codepoint: int, outline: Glyph, advance: int) -> Glyph:
        """結合文字を、直前の字のセル（x = 0より左）に重ねる。2字をつなぐ字は、次の字にもかける。"""
        if codepoint in VOICED_MARKS:
            # セルの左にあった余白を、右の余白にする
            right_edge = -(self._cell.full - advance) / 2 - outline.xMin
            return transformed(outline, dx=right_edge - outline.xMax)
        if codepoint in JOINING_MARKS:
            # 欧文を縮めない3:5などでは、元の高さだと背の高い字に重なるので、持ち上げる
            lift = max(0, self._cap_height + JOINING_GAP - outline.yMin)
            return transformed(outline, dx=-advance / 2, dy=lift)
        previous = self._cell.full if codepoint in ENCLOSING_MARKS else self._cell.half
        return transformed(outline, dx=-(previous + advance) / 2)


def _fit(outline: Glyph, advance: int, width: int) -> Glyph:
    """元の左右の余白のままセルの中央に置く。はみ出す字は、比率を保って縮め、字形を中央に置く。"""
    if outline.numberOfContours == 0:
        return outline
    dx = (width - advance) / 2
    if outline.xMin + dx >= 0 and outline.xMax + dx <= width:
        return transformed(outline, dx=dx)
    scale = min(1.0, (width - 2 * SIDE_MARGIN) / (outline.xMax - outline.xMin))
    return transformed(outline, scale=scale, dx=(width - (outline.xMin + outline.xMax) * scale) / 2)
