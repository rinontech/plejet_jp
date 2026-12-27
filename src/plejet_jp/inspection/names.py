"""名前、著作権表示、太さ、等幅の印の検査。"""

from collections.abc import Iterator

from plejet_jp.inspection.subject import Subject
from plejet_jp.settings import Weight

COPYRIGHT_ID = 0
LICENSE_ID = 13
# 予約フォント名。著作権表示のほかには使えない
RESERVED_NAME = "plex"
COPYRIGHT_HOLDERS = ("RinonTECH", "The JetBrains Mono Project Authors", "IBM Corp.")
LICENSE_NAME = "SIL Open Font License, Version 1.1"

# 太さごとの、スタイル名、usWeightClass、fsSelection（BOLDとREGULAR）、macStyle
STYLES = {
    Weight.REGULAR: ("Regular", 400, 0b1000000, 0),
    Weight.BOLD: ("Bold", 700, 0b0100000, 1),
}


def check_names(subject: Subject) -> Iterator[str]:
    names = subject.font["name"]
    style = STYLES[subject.weight][0]
    postscript_name = f"{subject.family.file_stem}-{style}"
    expected = {
        1: subject.family.name,
        2: style,
        4: f"{subject.family.name} {style}",
        5: f"Version {subject.version}",
        6: postscript_name,
    }
    for name_id, text in expected.items():
        actual = names.getDebugName(name_id)
        if actual != text:
            yield f"名前（ID {name_id}）が{text!r}ではありません: {actual!r}"
    if subject.path.name != f"{postscript_name}.ttf":
        yield f"ファイル名が{postscript_name}.ttfではありません"

    for record in names.names:
        if record.nameID != COPYRIGHT_ID and RESERVED_NAME in str(record).lower():
            yield f"名前（ID {record.nameID}）に、予約フォント名のPlexがあります: {record}"


def check_license(subject: Subject) -> Iterator[str]:
    names = subject.font["name"]
    copyright_text = names.getDebugName(COPYRIGHT_ID) or ""
    for holder in COPYRIGHT_HOLDERS:
        if holder not in copyright_text:
            yield f"著作権表示に{holder}がありません"
    if LICENSE_NAME not in (names.getDebugName(LICENSE_ID) or ""):
        yield "ライセンスの表記がありません"


def check_style(subject: Subject) -> Iterator[str]:
    """RegularとBoldが、同じファミリーの組として扱われるための印。"""
    _, weight_class, selection, mac_style = STYLES[subject.weight]
    os2 = subject.font["OS/2"]
    actual = (os2.usWeightClass, os2.fsSelection & 0b1100001, subject.font["head"].macStyle)
    if actual != (weight_class, selection, mac_style):
        yield f"太さの印が{subject.weight.value}と一致しません: {actual}"


def check_monospaced(subject: Subject) -> Iterator[str]:
    panose = subject.font["OS/2"].panose
    if not subject.font["post"].isFixedPitch:
        yield "post.isFixedPitchが、等幅になっていません"
    if (panose.bFamilyType, panose.bProportion) != (2, 9):
        yield "PANOSEが、等幅になっていません"
