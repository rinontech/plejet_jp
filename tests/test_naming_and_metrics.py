import pytest
from fontTools.ttLib import TTFont
from sample_fonts import make_latin_font

from plejet_jp.glyph_sources.base import CellMetrics
from plejet_jp.metrics import LineAndWidthMetrics
from plejet_jp.naming import IBM_PLEX_COPYRIGHT, JETBRAINS_MONO_COPYRIGHT, Naming
from plejet_jp.settings import Weight


def named(weight: Weight, version: str = "0.1.0") -> TTFont:
    copyrights = (JETBRAINS_MONO_COPYRIGHT, IBM_PLEX_COPYRIGHT)
    return Naming("PlejetJP NF", "PlejetJPNF", weight, version, copyrights).apply(make_latin_font())


def test_names_replace_the_material_names() -> None:
    names = named(Weight.BOLD)["name"]

    assert [names.getDebugName(i) for i in (1, 2, 4, 6)] == [
        "PlejetJP NF",
        "Bold",
        "PlejetJP NF Bold",
        "PlejetJPNF-Bold",
    ]
    assert names.getDebugName(5) == "Version 0.1.0"
    copyright_lines = names.getDebugName(0).splitlines()
    assert len(copyright_lines) == 3
    assert copyright_lines[1:] == [JETBRAINS_MONO_COPYRIGHT, IBM_PLEX_COPYRIGHT]
    assert "Sample" not in {str(record) for record in names.names}
    # 機能の表示名は残す
    assert names.getDebugName(256) == "Alternate a"


@pytest.mark.parametrize(
    ("weight", "mac_style", "selection", "weight_class"),
    [(Weight.REGULAR, 0, 0b11000000, 400), (Weight.BOLD, 1, 0b10100000, 700)],
)
def test_style_flags_agree(
    weight: Weight, mac_style: int, selection: int, weight_class: int
) -> None:
    font = named(weight)

    assert font["head"].macStyle == mac_style
    assert font["OS/2"].fsSelection == selection
    assert font["OS/2"].usWeightClass == weight_class


def test_revision_grows_with_the_version() -> None:
    versions = ["0.1.0", "0.1.1", "0.2.0", "0.10.0", "1.0.0"]

    revisions = [named(Weight.REGULAR, version)["head"].fontRevision for version in versions]

    assert revisions == sorted(set(revisions))


def test_line_and_width_metrics() -> None:
    cell = CellMetrics(half=540, full=1080, ascent=1020, descent=-300)

    font = LineAndWidthMetrics(cell).apply(make_latin_font())

    hhea, os2 = font["hhea"], font["OS/2"]
    assert (hhea.ascent, hhea.descent, hhea.lineGap) == (1020, -300, 0)
    assert (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap) == (1020, -300, 0)
    assert (os2.usWinAscent, os2.usWinDescent) == (1020, 300)
    assert font["post"].isFixedPitch
    assert (os2.panose.bFamilyType, os2.panose.bProportion) == (2, 9)
    assert os2.xAvgCharWidth == 540
    assert 17 in os2.getCodePageRanges()
