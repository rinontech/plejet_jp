"""記号（Nerd Fonts）の供給元。

記号のフォントでは、どのアイコンも、1em四方の枠に収まる大きさにそろえてある。
"""

from collections.abc import Set

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

from plejet_jp.glyph_sources.base import (
    CellMetrics,
    PlacedGlyph,
    flattened,
    simple_glyph,
    transformed,
)

PRIVATE_USE = (range(0xE000, 0xF900), range(0xF0000, 0x110000))
# Powerline系。セルの幅と行の高さいっぱいに伸ばす
SEPARATORS = range(0xE0B0, 0xE0D8)
# プログレスバーとスピナー。並べてつなぎ、また同じ場所で切り替えるので、1マスに収める
PROGRESS = range(0xEE00, 0xEE0C)
# そのほかのアイコンの幅の上限（半角の何倍か）
ICON_WIDTH = 1.5
# Powerline系を、続く側の隣のセルに重ねる幅
OVERLAP = 30
# 元の字形が枠からこの割合を超えてはみ出す側を、隣に続く側とみなす（細い炎の形は約0.7%で、続かない）
JOINING_OVERHANG = 0.01


class SymbolSource:
    def __init__(self, font: TTFont, cell: CellMetrics, characters: Set[int]) -> None:
        """charactersは、fontの収録文字のうち、この供給元が受け持つもの。"""
        self._font = font
        self._cell = cell
        self._names: dict[int, str] = {
            codepoint: name
            for codepoint, name in font.getBestCmap().items()
            if codepoint in characters
        }
        self._em: int = font["head"].unitsPerEm
        self._center = (font["hhea"].ascent + font["hhea"].descent) / 2

    def codepoints(self) -> frozenset[int]:
        return frozenset(self._names)

    def glyph(self, codepoint: int) -> PlacedGlyph:
        outline = flattened(self._font, self._names[codepoint])
        if outline.numberOfContours:
            if codepoint in SEPARATORS:
                outline = self._stretched(outline)
            else:
                outline = self._icon(outline, 1.0 if codepoint in PROGRESS else ICON_WIDTH)
        return PlacedGlyph(outline, self._cell.half)

    def _stretched(self, outline: Glyph) -> Glyph:
        """縦横の比率を変えて、セルいっぱいに伸ばす。続く側だけは、隣のセルに少し重ねる。"""
        overhang = self._em * JOINING_OVERHANG
        left = -OVERLAP if outline.xMin < -overhang else 0
        right = self._cell.half + (OVERLAP if outline.xMax > self._em + overhang else 0)
        bottom, top = self._cell.descent, self._cell.ascent
        scale_x = (right - left) / (outline.xMax - outline.xMin)
        scale_y = (top - bottom) / (outline.yMax - outline.yMin)
        coordinates = [
            (left + (x - outline.xMin) * scale_x, bottom + (y - outline.yMin) * scale_y)
            for x, y in outline.coordinates
        ]
        return simple_glyph(coordinates, outline.endPtsOfContours, outline.flags)

    def _icon(self, outline: Glyph, cells: float) -> Glyph:
        """1em四方の枠を、半角のcells倍の幅に合わせて、比率を保って縮める。

        大きさと左右の位置は、字形ではなく枠を基準に決める。月の満ち欠けのように、同じ枠の中で
        位置が変わる組を崩さないため。セルに収まれば中央に、収まらなければ左端から置く。
        """
        half = self._cell.half
        middle = self._em / 2
        # 枠の中央から左右に等しく取った、字形を含む幅
        width = 2 * max(middle - outline.xMin, outline.xMax - middle)
        scale = half * cells / self._em
        if cells > 1:
            scale = min(scale, half * cells / width)
        center = half / 2 if cells == 1 else max(half, width * scale) / 2
        line_center = (self._cell.ascent + self._cell.descent) / 2
        return transformed(
            outline,
            scale=scale,
            dx=center - middle * scale,
            dy=line_center - self._center * scale,
        )


def make_symbol_sources(font: TTFont, cell: CellMetrics) -> tuple[SymbolSource, SymbolSource]:
    """優先順位が違うので、私用領域とそれ以外の2つに分ける。"""
    characters = frozenset(font.getBestCmap())
    private = frozenset(c for c in characters if any(c in area for area in PRIVATE_USE))
    return SymbolSource(font, cell, private), SymbolSource(font, cell, characters - private)
