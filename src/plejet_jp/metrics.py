"""行の高さ、等幅の印、文字コードの範囲を書く後処理。

等幅の印は、OpenTypeの仕様のpost.isFixedPitch（0以外で等幅）とPANOSE（bFamilyTypeが2の
とき、bProportionが9で等幅）。WindowsのGDIは、xAvgCharWidthも1マスの幅として使う。
"""

from dataclasses import dataclass

from fontTools.ttLib import TTFont

from plejet_jp.glyph_sources.base import CellMetrics

PANOSE_LATIN_TEXT = 2
PANOSE_MONOSPACED = 9
CODE_PAGE_JAPANESE = 17


@dataclass(frozen=True)
class LineAndWidthMetrics:
    cell: CellMetrics

    def apply(self, font: TTFont) -> TTFont:
        ascent, descent = self.cell.ascent, self.cell.descent
        hhea, os2 = font["hhea"], font["OS/2"]
        hhea.ascent, hhea.descent, hhea.lineGap = ascent, descent, 0
        os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = ascent, descent, 0
        # winの下端は、下向きを正とする
        os2.usWinAscent, os2.usWinDescent = ascent, -descent

        font["post"].isFixedPitch = 1
        os2.panose.bFamilyType = PANOSE_LATIN_TEXT
        os2.panose.bProportion = PANOSE_MONOSPACED
        os2.xAvgCharWidth = self.cell.half

        os2.recalcUnicodeRanges(font)
        os2.setCodePageRanges(os2.getCodePageRanges() | {CODE_PAGE_JAPANESE})
        return font
