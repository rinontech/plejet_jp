"""合成。供給元を優先順位どおりに重ね、土台のフォントを1つのフォントに仕上げる。"""

from collections.abc import Mapping, Sequence

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

from plejet_jp.glyph_sources.base import GlyphSource, PlacedGlyph
from plejet_jp.widths import is_combining

MAX_GLYPHS = 65535
MARK_GLYPH_CLASS = 3


class CompositionError(Exception):
    """供給元を1つのフォントにまとめられない。"""


def compose(base: TTFont, sources: Sequence[GlyphSource]) -> TTFont:
    """sourcesは、優先するものから順に並べる。baseを書き換えて返す。

    土台がすでに同じ字形で描いている文字は、土台の字形をそのまま使う（合字や異体字の処理が、
    その字形の名前を参照しているため）。収録文字は、供給元の文字の和になる。
    """
    current: dict[int, str] = base.getBestCmap()
    order = list(base.getGlyphOrder())
    used_names = set(order)
    characters: dict[int, str] = {}
    added: dict[str, PlacedGlyph] = {}
    marks: list[str] = []

    for codepoint, source in sorted(_winners(sources).items()):
        placed = source.glyph(codepoint)
        name = current.get(codepoint)
        if name is None or not _draws(base, name, placed):
            name = _unused_name(codepoint, used_names)
            used_names.add(name)
            added[name] = placed
            if is_combining(codepoint):
                marks.append(name)
        characters[codepoint] = name

    _add_glyphs(base, [*order, *added], added)
    _set_characters(base, characters)
    base["GDEF"].table.GlyphClassDef.classDefs.update(dict.fromkeys(marks, MARK_GLYPH_CLASS))
    return remove_unused(base)


class UnusedRemoval:
    """後処理で機能を外したあとに、たどれなくなった字形を取り除く。"""

    def apply(self, font: TTFont) -> TTFont:
        return remove_unused(font)


def remove_unused(font: TTFont) -> TTFont:
    """文字からも機能からもたどれない字形と、使われない処理を取り除く。"""
    options = Options(
        layout_features=["*"],
        name_IDs=["*"],
        name_languages=["*"],
        glyph_names=True,
        notdef_outline=True,
        drop_tables=[],
        prune_unicode_ranges=False,
        prune_codepage_ranges=False,
    )
    subsetter = Subsetter(options)
    subsetter.populate(unicodes=font.getBestCmap())
    subsetter.subset(font)
    return font


def _winners(sources: Sequence[GlyphSource]) -> dict[int, GlyphSource]:
    winners: dict[int, GlyphSource] = {}
    for source in sources:
        for codepoint in source.codepoints():
            winners.setdefault(codepoint, source)
    return winners


def _draws(font: TTFont, name: str, placed: PlacedGlyph) -> bool:
    advance: int = font["hmtx"][name][0]
    return advance == placed.advance and bool(font["glyf"][name] == placed.outline)


def _unused_name(codepoint: int, used: set[str]) -> str:
    name = f"uni{codepoint:04X}" if codepoint <= 0xFFFF else f"u{codepoint:X}"
    while name in used:
        name += ".alt"
    return name


def _add_glyphs(font: TTFont, order: list[str], added: Mapping[str, PlacedGlyph]) -> None:
    if len(order) > MAX_GLYPHS:
        raise CompositionError(f"字形が{MAX_GLYPHS}個を超えています: {len(order)}個")
    glyphs = font["glyf"]
    metrics = font["hmtx"].metrics
    for name, placed in added.items():
        glyphs.glyphs[name] = placed.outline
        left = placed.outline.xMin if placed.outline.numberOfContours else 0
        metrics[name] = (placed.advance, left)
    font.setGlyphOrder(order)
    glyphs.setGlyphOrder(order)


def _set_characters(font: TTFont, characters: Mapping[int, str]) -> None:
    basic = {codepoint: name for codepoint, name in characters.items() if codepoint <= 0xFFFF}
    for table in font["cmap"].tables:
        if not table.isUnicode():
            raise CompositionError("土台のフォントに、Unicodeではない文字の対応表があります")
        table.cmap = dict(basic if table.format == 4 else characters)
