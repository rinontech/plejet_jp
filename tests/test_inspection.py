from collections.abc import Callable
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont
from sample_fonts import Box, make_font
from sample_project import REPOSITORY, make_project

from plejet_jp.cli import main
from plejet_jp.glyph_sources.base import CellMetrics
from plejet_jp.inspection.runner import inspect_file
from plejet_jp.inspection.widths import (
    COMBINING_AFTER_FULL,
    COMBINING_AFTER_HALF,
    FULL_CHARACTERS,
    HALF_CHARACTERS,
)
from plejet_jp.metrics import LineAndWidthMetrics
from plejet_jp.naming import IBM_PLEX_COPYRIGHT, JETBRAINS_MONO_COPYRIGHT, Naming
from plejet_jp.settings import Weight, load_settings

FAMILIES = load_settings(REPOSITORY / "config").families
FEATURES = """
feature dlig {
  sub uni0021 uni003D uni003D by not_equal.liga;
  sub uni003D uni003E by arrow.liga;
  sub uni002D uni003E by arrow.liga;
} dlig;
feature zero { sub uni0030 by zero.zero; } zero;
"""


def complete_font() -> TTFont:
    """公開の条件をすべて満たす、最小限のフォント。"""
    half: tuple[int, Box] = (540, (10, 0, 530, 700))
    widths: dict[str, tuple[int, Box | None]] = {}
    widths |= dict.fromkeys(HALF_CHARACTERS + "!=>-", half)
    widths |= dict.fromkeys(FULL_CHARACTERS + "か", (1080, (40, 0, 1040, 800)))
    widths |= dict.fromkeys(COMBINING_AFTER_HALF + COMBINING_AFTER_FULL, (0, (-300, 600, 0, 700)))
    widths["█"] = (540, (0, -300, 540, 1020))
    glyphs = {f"uni{ord(character):04X}": glyph for character, glyph in widths.items()}
    glyphs |= {name: half for name in (".notdef", "zero.zero", "not_equal.liga", "arrow.liga")}
    font = make_font(glyphs, {ord(c): f"uni{ord(c):04X}" for c in widths}, FEATURES)

    copyrights = (JETBRAINS_MONO_COPYRIGHT, IBM_PLEX_COPYRIGHT)
    Naming("PlejetJP", "PlejetJP", Weight.REGULAR, "0.1.0", copyrights).apply(font)
    return LineAndWidthMetrics(CellMetrics(540, 1080, 1020, -300)).apply(font)


def problems_of(font: TTFont, directory: Path, name: str = "PlejetJP-Regular.ttf") -> list[str]:
    material = directory / "material.ttf"
    make_font(
        {"a": (600, (0, 0, 9, 9)), "b": (1000, (0, 0, 9, 9))}, {ord("a"): "a", ord("あ"): "b"}
    ).save(material)
    path = directory / name
    font.save(path)
    return inspect_file(path, FAMILIES, "0.1.0", {weight: [material] for weight in Weight})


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


def default_ligatures(font: TTFont) -> None:
    font["GSUB"].table.FeatureList.FeatureRecord[0].FeatureTag = "calt"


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
        (default_ligatures, "=>が、既定で合字になります"),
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
