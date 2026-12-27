"""検査の対象と、文字を組んで確かめる道具。"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from plejet_jp.settings import Family, Weight


@dataclass(frozen=True)
class ShapedText:
    glyph_names: tuple[str, ...]
    advance: int


@dataclass(frozen=True)
class Subject:
    """完成したフォント1つと、それに期待する内容。"""

    path: Path
    font: TTFont
    family: Family
    weight: Weight
    version: str
    materials: Sequence[Path]
    """収録文字がすべて入っているはずの、材料のフォント。"""
    symbols: Path
    """記号のフォント。NF版は全文字が入り、NFなし版には混ざらないはず。"""
    _shaper: hb.Font

    @classmethod
    def load(
        cls,
        path: Path,
        family: Family,
        weight: Weight,
        version: str,
        materials: Sequence[Path],
        symbols: Path,
    ) -> "Subject":
        shaper = hb.Font(hb.Face(path.read_bytes()))
        return cls(path, TTFont(path), family, weight, version, materials, symbols, shaper)

    @property
    def characters(self) -> Mapping[int, str]:
        characters: Mapping[int, str] = self.font.getBestCmap()
        return characters

    def width(self, character: str) -> int | None:
        """文字の送り幅。収録していなければNone。"""
        name = self.characters.get(ord(character))
        return None if name is None else self.font["hmtx"][name][0]

    def shape(self, text: str, **features: bool) -> ShapedText:
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self._shaper, buffer, features)
        return ShapedText(
            tuple(self._shaper.glyph_to_string(info.codepoint) for info in buffer.glyph_infos),
            sum(position.x_advance for position in buffer.glyph_positions),
        )
