"""全角スペースの供給元。四隅のかぎ形の印で、目に見えるようにする。"""

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import Glyph

from plejet_jp.glyph_sources.base import CellMetrics, PlacedGlyph

IDEOGRAPHIC_SPACE = 0x3000
# 印は、漢字の枠（高さ1000、下端-120）より少し内側の正方形の四隅に置く
SIDE = 760
BOTTOM = 0
ARM = 170
STROKE = 40


class VisibleSpaceSource:
    def __init__(self, cell: CellMetrics) -> None:
        self._cell = cell

    def codepoints(self) -> frozenset[int]:
        return frozenset({IDEOGRAPHIC_SPACE})

    def glyph(self, codepoint: int) -> PlacedGlyph:
        if codepoint != IDEOGRAPHIC_SPACE:
            raise KeyError(codepoint)
        return PlacedGlyph(_corners((self._cell.full - SIDE) // 2), self._cell.full)


def _corners(left: int) -> Glyph:
    pen = TTGlyphPen(None)
    # 角の位置と、そこから内側へ向かう向き
    for x, dx in ((left, 1), (left + SIDE, -1)):
        for y, dy in ((BOTTOM, 1), (BOTTOM + SIDE, -1)):
            points = [
                (x, y),
                (x, y + ARM * dy),
                (x + STROKE * dx, y + ARM * dy),
                (x + STROKE * dx, y + STROKE * dy),
                (x + ARM * dx, y + STROKE * dy),
                (x + ARM * dx, y),
            ]
            # 輪郭の向きを、四隅とも時計回りにそろえる
            pen.moveTo(points[0])
            for point in points[1:] if dx == dy else reversed(points[1:]):
                pen.lineTo(point)
            pen.closePath()
    glyph = pen.glyph()
    glyph.recalcBounds(None)
    return glyph
