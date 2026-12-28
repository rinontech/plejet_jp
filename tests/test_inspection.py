from collections.abc import Callable
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont
from sample_fonts import Box, make_font, rectangles
from sample_project import REPOSITORY, make_project

from plejet_jp.cli import main
from plejet_jp.glyph_sources.base import CellMetrics
from plejet_jp.inspection.runner import inspect_file, inspect_set
from plejet_jp.inspection.widths import (
    COMBINING_AFTER_FULL,
    COMBINING_AFTER_HALF,
    FULL_CHARACTERS,
    HALF_CHARACTERS,
)
from plejet_jp.metrics import LineAndWidthMetrics
from plejet_jp.naming import (
    IBM_PLEX_COPYRIGHT,
    JETBRAINS_MONO_COPYRIGHT,
    NERD_FONTS_COPYRIGHT,
    Naming,
)
from plejet_jp.settings import Ligatures, Weight, load_settings

FAMILIES = {family.name: family for family in load_settings(REPOSITORY / "config").families}
LIGATURES = """
feature calt {
  sub uni0021 uni003D uni003D by not_equal.liga;
  sub uni003D uni003E by arrow.liga;
  sub uni002D uni003E by arrow.liga;
} calt;
"""
ZERO = """
feature zero { sub uni0030 by zero.zero; } zero;
"""


def complete_font(family_name: str = "PlejetJP") -> TTFont:
    """公開の条件をすべて満たす、最小限のフォント。"""
    family = FAMILIES[family_name]
    ligatures = family.ligatures is Ligatures.CONTEXTUAL
    half: tuple[int, Box] = (family.half, (10, 0, 530, 700))
    widths: dict[str, tuple[int, Box | None]] = {}
    widths |= dict.fromkeys(HALF_CHARACTERS + "!=>-", half)
    widths |= dict.fromkeys(FULL_CHARACTERS + "か", (family.full, (40, 0, 940, 800)))
    widths |= dict.fromkeys(COMBINING_AFTER_HALF + COMBINING_AFTER_FULL, (0, (-300, 600, 0, 700)))
    widths["█"] = (family.half, (0, -300, family.half, 1020))
    if family.symbols:
        widths["\ue000"] = half
    glyphs = {f"uni{ord(character):04X}": glyph for character, glyph in widths.items()}
    glyphs |= {name: half for name in (".notdef", "zero.zero", "not_equal.liga", "arrow.liga")}
    font = make_font(
        glyphs,
        {ord(c): f"uni{ord(c):04X}" for c in widths},
        (LIGATURES if ligatures else "") + ZERO,
    )

    copyrights = [JETBRAINS_MONO_COPYRIGHT, IBM_PLEX_COPYRIGHT]
    if family.symbols:
        copyrights.append(NERD_FONTS_COPYRIGHT)
    Naming(family.name, family.file_stem, Weight.REGULAR, "0.1.0", copyrights).apply(font)
    return LineAndWidthMetrics(CellMetrics(family.half, family.full, 1020, -300)).apply(font)


def problems_of(font: TTFont, directory: Path, name: str = "PlejetJP-Regular.ttf") -> list[str]:
    material = directory / "material.ttf"
    make_font(
        {"a": (600, (0, 0, 9, 9)), "b": (1000, (0, 0, 9, 9))}, {ord("a"): "a", ord("あ"): "b"}
    ).save(material)
    # 「a」は欧文の材料にもある文字で、記号のフォントでは形が違う
    symbols = directory / "symbols.ttf"
    symbol_font = make_font(
        {"a": (2000, (0, 0, 9, 9)), "s": (2000, (0, 0, 9, 9))}, {ord("a"): "a", 0xE000: "s"}
    )
    symbol_font["glyf"]["a"] = rectangles((0, 0, 4, 4), (5, 5, 9, 9))
    symbol_font.save(symbols)
    path = directory / name
    font.save(path)
    return inspect_file(
        path,
        tuple(FAMILIES.values()),
        "0.1.0",
        {weight: [material] for weight in Weight},
        {weight: symbols for weight in Weight},
    )


def test_a_complete_font_passes(tmp_path: Path) -> None:
    assert problems_of(complete_font(), tmp_path) == []


def narrow_kana(font: TTFont) -> None:
    font["hmtx"]["uni3042"] = (1000, 40)


def wide_arrow(font: TTFont) -> None:
    font["hmtx"]["uni2192"] = (1080, 10)


def spacing_mark(font: TTFont) -> None:
    font["hmtx"]["uni3099"] = (1080, 0)


def short_block(font: TTFont) -> None:
    for table in font["cmap"].tables:
        table.cmap[ord("█")] = "uni0061"


def line_gap(font: TTFont) -> None:
    font["hhea"].lineGap = 100


def missing_character(font: TTFont) -> None:
    for table in font["cmap"].tables:
        table.cmap = {c: name for c, name in table.cmap.items() if c != ord("a")}


def blank_character(font: TTFont) -> None:
    font["glyf"]["uni0061"] = make_font({"x": (0, None)}, {})["glyf"]["x"]


def ligatures_moved_to_dlig(font: TTFont) -> None:
    font["GSUB"].table.FeatureList.FeatureRecord[0].FeatureTag = "dlig"


def ligatures_that_cannot_be_disabled(font: TTFont) -> None:
    font["GSUB"].table.FeatureList.FeatureRecord[0].FeatureTag = "ccmp"


def no_slashed_zero(font: TTFont) -> None:
    font["GSUB"].table.FeatureList.FeatureRecord[1].FeatureTag = "zzzz"


def reserved_name(font: TTFont) -> None:
    font["name"].setName("Plex Compatible", 10, 3, 1, 0x409)


def missing_copyright(font: TTFont) -> None:
    font["name"].setName("Copyright 2026 RinonTECH", 0, 3, 1, 0x409)


def old_version(font: TTFont) -> None:
    font["name"].setName("Version 0.0.9", 5, 3, 1, 0x409)


def bold_flag(font: TTFont) -> None:
    font["head"].macStyle = 1


def proportional(font: TTFont) -> None:
    font["post"].isFixedPitch = 0


@pytest.mark.parametrize(
    ("damage", "message"),
    [
        (narrow_kana, "3種類ではありません"),
        (wide_arrow, "半角（540）ではない文字"),
        (spacing_mark, "結合文字の字幅が0ではありません"),
        (short_block, "ブロック要素"),
        (line_gap, "行の高さ（hhea）"),
        (missing_character, "欠けています: U+0061"),
        (blank_character, "空白になっています: U+0061"),
        (ligatures_moved_to_dlig, "=>が、既定で合字になりません"),
        (ligatures_that_cannot_be_disabled, "=>が、caltを無効にしても合字になります"),
        (no_slashed_zero, "zeroを指定しても"),
        (reserved_name, "予約フォント名"),
        (missing_copyright, "IBM Corp.がありません"),
        (old_version, "ID 5"),
        (bold_flag, "太さの印"),
        (proportional, "post.isFixedPitch"),
    ],
)
def test_damage_is_found(damage: Callable[[TTFont], None], message: str, tmp_path: Path) -> None:
    font = complete_font()
    damage(font)

    assert any(message in problem for problem in problems_of(font, tmp_path))


@pytest.mark.parametrize("family_name", FAMILIES)
def test_every_family_has_a_complete_form(family_name: str, tmp_path: Path) -> None:
    name = f"{FAMILIES[family_name].file_stem}-Regular.ttf"

    assert problems_of(complete_font(family_name), tmp_path, name) == []


def symbol_character(font: TTFont) -> None:
    for table in font["cmap"].tables:
        table.cmap[0xE000] = "uni0061"


def symbol_shape(font: TTFont) -> None:
    font["glyf"]["uni0061"] = rectangles((10, 0, 240, 300), (290, 400, 530, 700))


def no_symbol(font: TTFont) -> None:
    for table in font["cmap"].tables:
        table.cmap.pop(0xE000, None)


def half_width_of_the_other_ratio(font: TTFont) -> None:
    font["hmtx"]["uni0061"] = (540, 10)


@pytest.mark.parametrize(
    ("family_name", "damage", "message"),
    [
        ("PlejetJP", symbol_character, "記号が混ざっています: U+E000"),
        ("PlejetJP", symbol_shape, "記号の字形に置き換わっています: U+0061"),
        ("PlejetJP NF", no_symbol, "symbols.ttfの文字が欠けています: U+E000"),
        ("PlejetJP NF", missing_copyright, "Ryan L McIntyreがありません"),
        ("PlejetJP35", half_width_of_the_other_ratio, "3種類ではありません"),
    ],
)
def test_family_specific_damage_is_found(
    family_name: str, damage: Callable[[TTFont], None], message: str, tmp_path: Path
) -> None:
    font = complete_font(family_name)
    damage(font)
    name = f"{FAMILIES[family_name].file_stem}-Regular.ttf"

    assert any(message in problem for problem in problems_of(font, tmp_path, name))


def test_nl_must_not_have_ligatures(tmp_path: Path) -> None:
    # 合字のある版を、NL版の名前で調べる
    problems = problems_of(complete_font(), tmp_path, "PlejetJPNL-Regular.ttf")

    assert "=>が、既定で合字になります" in problems


def saved(font: TTFont, path: Path) -> Path:
    font.save(path)
    return path


def test_a_set_of_distinct_families_passes(tmp_path: Path) -> None:
    paths = [
        saved(complete_font(name), tmp_path / f"{FAMILIES[name].file_stem}-Regular.ttf")
        for name in FAMILIES
    ]

    assert inspect_set(paths) == []


def test_families_must_not_share_a_name(tmp_path: Path) -> None:
    paths = [
        saved(complete_font(), tmp_path / "PlejetJP-Regular.ttf"),
        saved(complete_font(), tmp_path / "PlejetJPNL-Regular.ttf"),
    ]

    problems = inspect_set(paths)

    assert any("同じ名前'PlejetJP'" in problem for problem in problems)
    assert any("PostScript名" in problem for problem in problems)


def test_regular_and_bold_must_share_a_name(tmp_path: Path) -> None:
    paths = [
        saved(complete_font(), tmp_path / "PlejetJP-Regular.ttf"),
        saved(complete_font("PlejetJP NL"), tmp_path / "PlejetJP-Bold.ttf"),
    ]

    assert any("ファミリー名が違います" in problem for problem in inspect_set(paths))


def test_unknown_files_are_reported(tmp_path: Path) -> None:
    assert problems_of(complete_font(), tmp_path, "Unknown-Regular.ttf") == [
        "ファイル名が、どのファミリーの定義にも当たりません"
    ]


def test_command_fails_when_a_problem_is_found(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = make_project(tmp_path)
    assert main(["inspect"], root=project) == 1
    assert "検査するフォントがありません" in capsys.readouterr().err

    # 小さな材料には矢印などがないので、検査は不合格になる
    main(["build", "--family", "PlejetJP", "--weight", "regular"], root=project)
    assert main(["inspect"], root=project) == 1
    assert "PlejetJP-Regular.ttf: 問題があります" in capsys.readouterr().out
