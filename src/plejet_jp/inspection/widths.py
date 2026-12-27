"""字幅と高さの検査。"""

import unicodedata
from collections.abc import Iterator
from math import lcm

from plejet_jp.inspection.subject import Subject

LINE_TOP = 1020
LINE_BOTTOM = -300

HALF_CHARACTERS = "aW0{}←↑→↓…○●□■△±×÷°αЯｱﾞ" + "".join(map(chr, range(0x2500, 0x25A0)))
FULL_CHARACTERS = "あア漢（）［］｛｝①※★―\u3000"
COMBINING_AFTER_HALF = "\u0301\u0305"
COMBINING_AFTER_FULL = "\u3099\u309a\u20dd\u20de"


def check_widths(subject: Subject) -> Iterator[str]:
    half, full = subject.family.half, subject.family.full
    actual = {advance for advance, _ in subject.font["hmtx"].metrics.values()}
    if actual != {0, half, full}:
        yield f"字幅が0、{half}、{full}の3種類ではありません: {sorted(actual)}"
    yield from _check_characters(subject, HALF_CHARACTERS, half, "半角")
    yield from _check_characters(subject, FULL_CHARACTERS, full, "全角")

    combining = [c for c in subject.characters if unicodedata.category(chr(c)) in {"Mn", "Me"}]
    wide = [f"U+{c:04X}" for c in combining if subject.width(chr(c)) != 0]
    if wide:
        yield f"結合文字の字幅が0ではありません: {wide}"


def check_shaped_widths(subject: Subject) -> Iterator[str]:
    """実際に組んだときの幅。1:2なら半角2字と全角1字、3:5なら半角5字と全角3字が等しい。"""
    half, full = subject.family.half, subject.family.full
    line = lcm(half, full) * 5
    for character, width in (("a", half), ("─", half), ("あ", full), ("｛", full)):
        advance = subject.shape(character * (line // width)).advance
        if advance != line:
            yield f"{character!r}を{line // width}字並べた幅が{line}ではありません: {advance}"
    for base, marks, width in (
        ("a", COMBINING_AFTER_HALF, half),
        ("か", COMBINING_AFTER_FULL, full),
    ):
        for mark in marks:
            advance = subject.shape(base + mark).advance
            if advance != width:
                yield f"{base!r}とU+{ord(mark):04X}を組んだ幅が{width}ではありません: {advance}"


def check_heights(subject: Subject) -> Iterator[str]:
    hhea, os2 = subject.font["hhea"], subject.font["OS/2"]
    lines = {
        "hhea": (hhea.ascent, hhea.descent, hhea.lineGap),
        "typo": (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap),
        "win": (os2.usWinAscent, -os2.usWinDescent, 0),
    }
    for table, line in lines.items():
        if line != (LINE_TOP, LINE_BOTTOM, 0):
            yield f"行の高さ（{table}）が違います: {line}"

    name = subject.characters.get(ord("█"))
    block = subject.font["glyf"][name] if name else None
    if block is None or block.yMax < LINE_TOP or block.yMin > LINE_BOTTOM:
        yield "ブロック要素（█）の高さが、行の高さに足りません"


def _check_characters(subject: Subject, characters: str, width: int, label: str) -> Iterator[str]:
    wrong = {c: subject.width(c) for c in characters if subject.width(c) != width}
    if wrong:
        yield f"{label}（{width}）ではない文字があります: {wrong}"
