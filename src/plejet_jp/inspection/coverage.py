"""収録文字の検査。"""

from collections.abc import Iterator, Sequence

from fontTools.ttLib import TTFont

from plejet_jp.inspection.subject import Subject

MAX_LISTED = 10
# 形を比べるときに許す、丸めの誤差（1em = 1000）
TOLERANCE = 2


def check_coverage(subject: Subject) -> Iterator[str]:
    """材料の文字が1つも欠けず、字形のある文字が空白になっていないこと。

    NF版は、記号のフォントの文字もすべて必要。
    """
    characters = subject.characters
    glyphs = subject.font["glyf"]
    symbols = [subject.symbols] if subject.family.symbols else []
    for path in (*subject.materials, *symbols):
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


def check_no_symbols(subject: Subject) -> Iterator[str]:
    """NFなし版に、記号のフォントの文字や字形が混ざっていないこと。

    欧文と和文の材料にもある文字（少数のPowerline記号など）は、材料の字形ならよい。
    """
    if subject.family.symbols:
        return
    materials = [(font, font.getBestCmap()) for font in map(TTFont, subject.materials)]
    added, replaced = [], []
    for codepoint in TTFont(subject.symbols).getBestCmap():
        name = subject.characters.get(codepoint)
        if name is None:
            continue
        original = next(((f, cmap) for f, cmap in materials if codepoint in cmap), None)
        if original is None:
            added.append(codepoint)
        elif not _same_shape(subject.font, name, original[0], original[1][codepoint]):
            replaced.append(codepoint)
    if added:
        yield f"記号が混ざっています: {_listed(added)}"
    if replaced:
        yield f"材料の字形が、記号の字形に置き換わっています: {_listed(replaced)}"


def _same_shape(font: TTFont, name: str, material: TTFont, material_name: str) -> bool:
    """拡大縮小と移動を除いて、同じ輪郭であること。縦と横の倍率は、違っていてよい。"""
    points, ends, flags = font["glyf"][name].getCoordinates(font["glyf"])
    original, original_ends, original_flags = material["glyf"][material_name].getCoordinates(
        material["glyf"]
    )
    on_curve = [flag & 1 for flag in flags]
    if list(ends) != list(original_ends) or on_curve != [flag & 1 for flag in original_flags]:
        return False
    for axis in (0, 1):
        values = [point[axis] for point in points]
        if not values:
            continue
        expected = _fitted([point[axis] for point in original], values)
        if any(abs(a - b) > TOLERANCE for a, b in zip(values, expected, strict=True)):
            return False
    return True


def _fitted(source: Sequence[float], target: Sequence[float]) -> list[float]:
    """sourceの値を、targetと同じ範囲になるように伸び縮みさせる。"""
    span = max(source) - min(source)
    scale = (max(target) - min(target)) / span if span else 0
    return [min(target) + (value - min(source)) * scale for value in source]


def _listed(codepoints: list[int]) -> str:
    shown = "、".join(f"U+{codepoint:04X}" for codepoint in sorted(codepoints)[:MAX_LISTED])
    return f"{shown} など{len(codepoints)}字" if len(codepoints) > MAX_LISTED else shown
