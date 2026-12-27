"""テストの中で作る、小さなフォント。材料がなくてもテストが動くようにする。"""

from array import array
from collections.abc import Mapping
from typing import Any

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program

Box = tuple[int, int, int, int]
"""xMin, yMin, xMax, yMax"""

LATIN_FEATURES = """
languagesystem DFLT dflt;
languagesystem latn dflt;
languagesystem latn TRK;
markClass acutecomb <anchor -300 600> @TOP;
feature calt { sub equal greater by equal_greater.liga; } calt;
feature zero { sub zero by zero.zero; } zero;
feature ss01 { featureNames { name 3 1 0x409 "Alternate a"; }; sub a by a.ss01; } ss01;
feature mark { pos base a <anchor 300 600> mark @TOP; } mark;
"""


def rectangles(*boxes: Box) -> Any:
    pen = TTGlyphPen(None)
    for x_min, y_min, x_max, y_max in boxes:
        pen.moveTo((x_min, y_min))
        pen.lineTo((x_min, y_max))
        pen.lineTo((x_max, y_max))
        pen.lineTo((x_max, y_min))
        pen.closePath()
    return pen.glyph()


def ring() -> Any:
    """「o」の代わりの、中の空いた輪。"""
    pen = TTGlyphPen(None)
    for left, bottom, right, top, clockwise in (
        (80, 0, 520, 550, True),
        (160, 80, 440, 470, False),
    ):
        middle, center = (left + right) // 2, (bottom + top) // 2
        corners = [(left, bottom), (left, top), (right, top), (right, bottom)]
        edges = [(left, center), (middle, top), (right, center), (middle, bottom)]
        if not clockwise:
            corners, edges = [corners[0], *reversed(corners[1:])], [*reversed(edges)]
        pen.moveTo(edges[-1])
        for corner, edge in zip(corners, edges, strict=True):
            pen.qCurveTo(corner, edge)
        pen.closePath()
    return pen.glyph()


def make_font(
    glyphs: Mapping[str, tuple[int, Box | None]],
    characters: Mapping[int, str],
    features: str = "",
    *,
    units_per_em: int = 1000,
    ascent: int = 1020,
    descent: int = -300,
) -> TTFont:
    builder = FontBuilder(units_per_em, isTTF=True)
    glyphs = {".notdef": (600, (50, 0, 550, 700)), **glyphs}
    builder.setupGlyphOrder(list(glyphs))
    builder.setupCharacterMap(dict(characters))
    builder.setupGlyf({n: rectangles(*([box] if box else [])) for n, (_, box) in glyphs.items()})
    builder.setupHorizontalMetrics(
        {name: (advance, box[0] if box else 0) for name, (advance, box) in glyphs.items()}
    )
    builder.setupHorizontalHeader(ascent=ascent, descent=descent)
    builder.setupNameTable({"familyName": "Sample", "styleName": "Regular"})
    builder.setupOS2(
        version=4, sTypoAscender=1020, sTypoDescender=-300, sxHeight=550, sCapHeight=730
    )
    builder.setupPost()
    if features:
        addOpenTypeFeaturesFromString(builder.font, features)
    return builder.font


def make_latin_font() -> TTFont:
    """欧文の材料の代わり。合字、異体字、結合文字、部品を使う字形、ヒントを持つ。"""
    font = make_font(
        {
            "a": (600, (100, 0, 500, 550)),
            "a.ss01": (600, (120, 0, 480, 550)),
            "aacute": (600, None),
            "o": (600, None),
            "zero": (600, (80, 0, 520, 730)),
            "zero.zero": (600, (81, 0, 520, 730)),
            "equal": (600, (60, 200, 540, 400)),
            "greater": (600, (61, 100, 540, 600)),
            "equal_greater.liga": (600, (-540, 100, 540, 600)),
            "arrowright": (600, (40, 200, 560, 500)),
            "block": (600, (0, -300, 600, 1020)),
            "uniE0B0": (600, (-40, -300, 600, 1020)),
            "uniFF5B": (600, (200, -100, 400, 900)),
            "acutecomb": (0, (-400, 600, -200, 800)),
            "unused": (600, (1, 1, 2, 2)),
        },
        {
            ord("a"): "a",
            ord("á"): "aacute",
            ord("o"): "o",
            ord("0"): "zero",
            ord("="): "equal",
            ord(">"): "greater",
            ord("→"): "arrowright",
            ord("█"): "block",
            0xE0B0: "uniE0B0",
            ord("｛"): "uniFF5B",
            0x0301: "acutecomb",
        },
        LATIN_FEATURES,
    )
    # ttfautohintは、「o」の線の太さを基準にする
    font["glyf"]["o"] = ring()

    pen = TTGlyphPen(font.getGlyphSet())
    pen.addComponent("a", (1, 0, 0, 1, 0, 0))
    pen.addComponent("acutecomb", (1, 0, 0, 1, 600, 5))
    font["glyf"]["aacute"] = pen.glyph()

    for tag in ("fpgm", "prep"):
        font[tag] = newTable(tag)
        font[tag].program = Program()
        font[tag].program.fromAssembly(["PUSHB[ ] 0", "POP[ ]"])
    font["cvt "] = newTable("cvt ")
    font["cvt "].values = array("h", [1, 2])
    font["glyf"]["a"].program.fromAssembly(["PUSHB[ ] 0", "POP[ ]"])
    font["head"].flags = 0b1111
    return font


def make_japanese_font() -> TTFont:
    """和文の材料の代わり。幅0の字形を持たず、結合文字にも送り幅がある。"""
    return make_font(
        {
            "a": (560, (50, 0, 510, 540)),
            "uni3042": (1000, (100, -50, 900, 800)),
            "uniFF71": (500, (30, -30, 450, 730)),
            "uni0250": (700, (50, 0, 650, 550)),
            "uni029D": (260, (-120, -200, 250, 700)),
            "uniFF5B": (1000, (600, -80, 940, 840)),
            "uni2011": (420, (60, 200, 360, 280)),
            "uni2002": (500, None),
            "uni3000": (1000, None),
            "uni0305": (500, (0, 880, 500, 950)),
            "uni0361": (630, (25, 728, 605, 880)),
            "uni20DD": (1000, (40, -80, 960, 840)),
            "uni3099": (1000, (45, 590, 305, 836)),
        },
        {
            ord("a"): "a",
            0x3042: "uni3042",
            0xFF71: "uniFF71",
            0x0250: "uni0250",
            0x029D: "uni029D",
            0xFF5B: "uniFF5B",
            0x2011: "uni2011",
            0x2002: "uni2002",
            0x3000: "uni3000",
            0x0305: "uni0305",
            0x0361: "uni0361",
            0x20DD: "uni20DD",
            0x3099: "uni3099",
        },
    )


def make_symbol_font() -> TTFont:
    """記号の材料の代わり。1em = 2000で、アイコンの枠は横0〜2000、縦-400〜1600。"""
    boxes: dict[int, Box | None] = {
        ord("→"): (200, 200, 1800, 1000),
        0x2630: (200, 0, 1800, 1200),
        0xE0A0: (600, -400, 1400, 1600),
        0xE0B0: (-120, -410, 1300, 1610),
        0xE0B1: (0, -400, 1400, 1600),
        0xE0B2: (700, -410, 2120, 1610),
        0xE0C1: (-10, -406, 2010, 1640),
        0xE394: (1000, -400, 2000, 1600),
        0xE74D: (-50, -100, 2050, 1300),
        0xEC03: None,
        0xEE04: (-100, -270, 2100, 1470),
        0xEE07: (1000, 100, 2000, 1600),
        0xF015: (0, -400, 2000, 1600),
    }
    return make_font(
        {f"uni{codepoint:04X}": (2000, box) for codepoint, box in boxes.items()},
        {codepoint: f"uni{codepoint:04X}" for codepoint in boxes},
        units_per_em=2000,
        ascent=1600,
        descent=-400,
    )
