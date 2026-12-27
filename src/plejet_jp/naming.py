"""名前、著作権表示、版、太さの表示を書く後処理。"""

from collections.abc import Sequence
from dataclasses import dataclass

from fontTools.ttLib import TTFont

from plejet_jp.settings import Weight

COPYRIGHT = "Copyright 2026 RinonTECH (https://github.com/rinontech/plejet_jp)"
# 材料の著作権表示。それぞれに付属するライセンス文の表記のまま載せる（省かない）
JETBRAINS_MONO_COPYRIGHT = (
    "Copyright 2020 The JetBrains Mono Project Authors (https://github.com/JetBrains/JetBrainsMono)"
)
IBM_PLEX_COPYRIGHT = 'Copyright © 2017 IBM Corp. with Reserved Font Name "Plex"'
# 元の表記には名前がないので、何の著作権かが分かるように、名前とURLを添える
NERD_FONTS_COPYRIGHT = (
    "Copyright (c) 2014 Ryan L McIntyre (Nerd Fonts, https://github.com/ryanoasis/nerd-fonts)"
)

LICENSE = (
    "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
    "This license is available with a FAQ at: https://openfontlicense.org"
)
LICENSE_URL = "https://openfontlicense.org"

WINDOWS_ENGLISH = (3, 1, 0x409)
# これより小さい番号は用途が決まっている。以上は、機能の表示名（ss01など）が使う
FIRST_FEATURE_NAME_ID = 256
# ベンダーIDは登録していないので、仕様に従って空白にする
NO_VENDOR = "    "

STYLES = {Weight.REGULAR: ("Regular", 400), Weight.BOLD: ("Bold", 700)}

FS_BOLD = 1 << 5
FS_REGULAR = 1 << 6
FS_USE_TYPO_METRICS = 1 << 7
MAC_BOLD = 1 << 0


def style_name(weight: Weight) -> str:
    return STYLES[weight][0]


@dataclass(frozen=True)
class Naming:
    family: str
    file_stem: str
    weight: Weight
    version: str
    """SemVer（例: 0.1.0）。"""
    material_copyrights: Sequence[str]

    def apply(self, font: TTFont) -> TTFont:
        style, weight_class = STYLES[self.weight]
        postscript_name = f"{self.file_stem}-{style}"
        self._write_names(
            font,
            {
                0: "\n".join([COPYRIGHT, *self.material_copyrights]),
                1: self.family,
                2: style,
                3: f"{self.version};{postscript_name}",
                4: f"{self.family} {style}",
                5: f"Version {self.version}",
                6: postscript_name,
                13: LICENSE,
                14: LICENSE_URL,
            },
        )
        bold = self.weight is Weight.BOLD
        font["head"].fontRevision = _revision(self.version)
        font["head"].macStyle = MAC_BOLD if bold else 0
        os2 = font["OS/2"]
        os2.usWeightClass = weight_class
        os2.fsSelection = FS_USE_TYPO_METRICS | (FS_BOLD if bold else FS_REGULAR)
        os2.achVendID = NO_VENDOR
        return font

    @staticmethod
    def _write_names(font: TTFont, names: dict[int, str]) -> None:
        """材料の名前を残さず書き直す。機能の表示名だけは引き継ぐ。"""
        table = font["name"]
        table.names = [
            record
            for record in table.names
            if record.nameID >= FIRST_FEATURE_NAME_ID
            and (record.platformID, record.platEncID, record.langID) == WINDOWS_ENGLISH
        ]
        for name_id, text in names.items():
            table.setName(text, name_id, *WINDOWS_ENGLISH)


def _revision(version: str) -> float:
    """1.2.3を1.0203にする。版が上がれば必ず大きくなる（minorとpatchは99まで）。"""
    major, minor, patch = (int(part) for part in version.split("."))
    if minor > 99 or patch > 99:
        raise ValueError(f"版の番号が大きすぎます: {version}")
    return major + minor / 100 + patch / 10000
