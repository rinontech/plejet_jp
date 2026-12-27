"""収録文字の検査。"""

from collections.abc import Iterator

from fontTools.ttLib import TTFont

from plejet_jp.inspection.subject import Subject

MAX_LISTED = 10


def check_coverage(subject: Subject) -> Iterator[str]:
    """材料の文字が1つも欠けず、字形のある文字が空白になっていないこと。"""
    characters = subject.characters
    glyphs = subject.font["glyf"]
    for path in subject.materials:
        material = TTFont(path)
        expected = material.getBestCmap()
        missing = [codepoint for codepoint in expected if codepoint not in characters]
        if missing:
            yield f"{path.name}の文字が欠けています: {_listed(missing)}"
        blank = [
            codepoint
            for codepoint, name in expected.items()
            if codepoint in characters
            and material["glyf"][name].numberOfContours != 0
            and glyphs[characters[codepoint]].numberOfContours == 0
        ]
        if blank:
            yield f"{path.name}の文字が空白になっています: {_listed(blank)}"


def _listed(codepoints: list[int]) -> str:
    shown = "、".join(f"U+{codepoint:04X}" for codepoint in sorted(codepoints)[:MAX_LISTED])
    return f"{shown} など{len(codepoints)}字" if len(codepoints) > MAX_LISTED else shown
