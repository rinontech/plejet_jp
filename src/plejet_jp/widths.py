"""字幅の判定。文字ごとに、幅0・半角・全角のどれにするかを決める。"""

import unicodedata
from collections.abc import Set
from enum import Enum

from fontTools.unicodedata import script

HALF_WIDTH_SCRIPTS = frozenset({"Latn", "Grek", "Cyrl"})
HALF_WIDTH_FORMS = (range(0xFF61, 0xFFDD), range(0xFFE8, 0xFFEF))
FULL_WIDTH_FORMS = range(0xFF01, 0xFF61)


class WidthClass(Enum):
    ZERO = 0
    HALF = 1
    FULL = 2


def is_combining(codepoint: int) -> bool:
    """直前の文字に重ねる文字（結合文字）か。"""
    return unicodedata.category(chr(codepoint)) in {"Mn", "Me"}


def latin_width(advance: int) -> WidthClass:
    """欧文の等幅フォントの字。元の送り幅だけで決まる。"""
    return WidthClass.ZERO if advance == 0 else WidthClass.HALF


def japanese_width(codepoint: int, half_width: Set[int]) -> WidthClass:
    """和文フォントの字。元の送り幅は使わない。half_widthは、例外として半角にする字。"""
    if is_combining(codepoint):
        return WidthClass.ZERO
    if codepoint in half_width or any(codepoint in forms for forms in HALF_WIDTH_FORMS):
        return WidthClass.HALF
    if _is_western_letter(codepoint) and codepoint not in FULL_WIDTH_FORMS:
        return WidthClass.HALF
    return WidthClass.FULL


def _is_western_letter(codepoint: int) -> bool:
    character = chr(codepoint)
    return (
        unicodedata.category(character).startswith("L") and script(character) in HALF_WIDTH_SCRIPTS
    )
