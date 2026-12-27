"""ファミリーの定義から、土台、供給元の並び、後処理の並びを組み立てる。

記号と合字の有無を見て、合成の内容を変えるのは、このモジュールだけ。
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from fontTools.ttLib import TTFont

from plejet_jp.composer import UnusedRemoval
from plejet_jp.features import DiscretionaryLigatures, NoLigatures
from plejet_jp.glyph_sources.base import CellMetrics, GlyphSource
from plejet_jp.glyph_sources.japanese import JapaneseSource
from plejet_jp.glyph_sources.latin import LatinSource, make_latin_base
from plejet_jp.glyph_sources.symbols import make_symbol_sources
from plejet_jp.glyph_sources.visible_space import VisibleSpaceSource
from plejet_jp.hinting import AutoHinting
from plejet_jp.metrics import LineAndWidthMetrics
from plejet_jp.naming import (
    IBM_PLEX_COPYRIGHT,
    JETBRAINS_MONO_COPYRIGHT,
    NERD_FONTS_COPYRIGHT,
    Naming,
)
from plejet_jp.settings import CharacterRules, Family, Ligatures, Weight

LATIN = "jetbrains_mono"
JAPANESE = "plex_sans_jp"
SYMBOLS = "nerd_fonts_symbols"

# 行の高さ。全ファミリーで、JetBrains Monoの元の値にそろえる
ASCENT = 1020
DESCENT = -300


class FontStep(Protocol):
    def apply(self, font: TTFont) -> TTFont: ...


@dataclass(frozen=True)
class Recipe:
    base: TTFont
    sources: Sequence[GlyphSource]
    steps: Sequence[FontStep]


def make_recipe(
    family: Family,
    weight: Weight,
    characters: CharacterRules,
    version: str,
    materials: Mapping[str, Mapping[Weight, Path]],
) -> Recipe:
    """materialsは、材料のidと太さごとのフォントファイル。"""
    cell = CellMetrics(family.half, family.full, ASCENT, DESCENT)
    base = make_latin_base(
        TTFont(materials[LATIN][weight]), family.latin_scale, characters.keep_height
    )
    copyrights = [JETBRAINS_MONO_COPYRIGHT, IBM_PLEX_COPYRIGHT]
    sources: list[GlyphSource] = [
        LatinSource(base, cell, characters.latin_excluded),
        JapaneseSource(
            TTFont(materials[JAPANESE][weight]),
            cell,
            characters.half_width,
            base["OS/2"].sCapHeight,
        ),
    ]
    if family.symbols:
        private_use, others = make_symbol_sources(TTFont(materials[SYMBOLS][weight]), cell)
        sources = [private_use, *sources, others]
        copyrights.append(NERD_FONTS_COPYRIGHT)
    ligature_steps: list[FontStep] = (
        [DiscretionaryLigatures()]
        if family.ligatures is Ligatures.DISCRETIONARY
        else [NoLigatures(), UnusedRemoval()]
    )
    return Recipe(
        base=base,
        sources=(VisibleSpaceSource(cell), *sources),
        steps=(
            *ligature_steps,
            Naming(family.name, family.file_stem, weight, version, copyrights),
            LineAndWidthMetrics(cell),
            AutoHinting(),
        ),
    )
