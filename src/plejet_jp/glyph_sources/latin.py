"""欧文（JetBrains Mono）の供給元と、合成の土台。"""

from collections.abc import Sequence, Set

from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem

from plejet_jp.glyph_sources.base import (
    CellMetrics,
    GlyphSourceError,
    PlacedGlyph,
    flattened,
    simple_glyph,
)
from plejet_jp.widths import WidthClass, latin_width

UNITS_PER_EM = 1000
HINTING_TABLES = ("fpgm", "prep", "cvt ")
# headのflagsのうち、ヒントの命令に関わるもの（bit 2〜4）
HINTING_FLAGS = 0b11100


def make_latin_base(font: TTFont, scale: float, keep_height: Sequence[range]) -> TTFont:
    """欧文のフォントを、合成の土台に変える（渡したフォントを書き換えて返す）。

    字形、送り幅、結合文字の位置をまとめてscale倍にする。keep_heightの文字は横だけを変える。
    """
    if font["head"].unitsPerEm != UNITS_PER_EM:
        raise GlyphSourceError(f"欧文のフォントの1emが{UNITS_PER_EM}ではありません")
    _remove_hinting(font)

    glyphs = font["glyf"]
    outlines = {name: flattened(font, name) for name in font.getGlyphOrder()}
    for name, outline in outlines.items():
        glyphs[name] = outline

    originals = {
        name: list(glyphs[name].coordinates)
        for codepoint, name in font.getBestCmap().items()
        if any(codepoint in kept for kept in keep_height) and glyphs[name].numberOfContours
    }
    scale_upem(font, round(UNITS_PER_EM * scale))
    font["head"].unitsPerEm = UNITS_PER_EM
    for name, original in originals.items():
        scaled = glyphs[name]
        coordinates = [(x, y) for (x, _), (_, y) in zip(scaled.coordinates, original, strict=True)]
        glyphs[name] = simple_glyph(coordinates, scaled.endPtsOfContours, scaled.flags)
    return font


def _remove_hinting(font: TTFont) -> None:
    for tag in HINTING_TABLES:
        if tag in font:
            del font[tag]
    font["head"].flags &= ~HINTING_FLAGS


class LatinSource:
    def __init__(self, base: TTFont, cell: CellMetrics, excluded: Set[int]) -> None:
        """baseはmake_latin_baseの結果。excludedは、ほかの供給元に譲る文字。"""
        self._glyphs = base["glyf"]
        self._advances = base["hmtx"]
        self._names: dict[int, str] = {
            codepoint: name
            for codepoint, name in base.getBestCmap().items()
            if codepoint not in excluded
        }
        self._widths = {WidthClass.ZERO: 0, WidthClass.HALF: cell.half}

    def codepoints(self) -> frozenset[int]:
        return frozenset(self._names)

    def glyph(self, codepoint: int) -> PlacedGlyph:
        name = self._names[codepoint]
        advance = self._advances[name][0]
        if advance != self._widths[latin_width(advance)]:
            raise GlyphSourceError(f"欧文のU+{codepoint:04X}の字幅{advance}が、半角と一致しません")
        return PlacedGlyph(self._glyphs[name], advance)
