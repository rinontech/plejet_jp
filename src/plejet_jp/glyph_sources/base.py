"""字形の供給元の約束と、供給元が共通で使う道具。"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from fontTools.misc.roundTools import otRound
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program


class GlyphSourceError(Exception):
    """供給元から字形を取り出せない、または字形がセルの約束に合わない。"""


@dataclass(frozen=True)
class CellMetrics:
    half: int
    full: int
    ascent: int
    descent: int


@dataclass(frozen=True)
class PlacedGlyph:
    """セルに収めた字形。1em = 1000で、セルの左端がx = 0。"""

    outline: Glyph
    """輪郭。ほかの字形を部品として参照しない。"""
    advance: int


class GlyphSource(Protocol):
    def codepoints(self) -> frozenset[int]: ...

    def glyph(self, codepoint: int) -> PlacedGlyph: ...


def simple_glyph(coordinates: Any, end_points: Sequence[int], flags: Any) -> Glyph:
    """輪郭だけの字形を作る。座標は整数に丸める。"""
    glyph = Glyph()
    glyph.numberOfContours = len(end_points)
    if end_points:
        glyph.coordinates = GlyphCoordinates([(otRound(x), otRound(y)) for x, y in coordinates])
        glyph.endPtsOfContours = list(end_points)
        glyph.flags = bytearray(flags)
        glyph.program = Program()
        glyph.program.fromBytecode(b"")
        glyph.recalcBounds(None)
    return glyph


def flattened(font: TTFont, glyph_name: str) -> Glyph:
    """フォントの字形を、部品を展開し、ヒントの命令を除いて複製する。"""
    table = font["glyf"]
    return simple_glyph(*table[glyph_name].getCoordinates(table))


def transformed(outline: Glyph, *, scale: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Glyph:
    """原点を中心に拡大縮小してから動かす。"""
    if outline.numberOfContours == 0:
        return outline
    coordinates = [(x * scale + dx, y * scale + dy) for x, y in outline.coordinates]
    return simple_glyph(coordinates, outline.endPtsOfContours, outline.flags)
