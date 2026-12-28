"""フォントとライセンス文をzipにする。

同じファイルからは同じzipができるように、ファイルの並び、日時、属性を固定する。
"""

import zipfile
from collections.abc import Mapping, Sequence
from pathlib import Path

from plejet_jp.build import font_path
from plejet_jp.settings import Family, Weight

FIXED_DATE_TIME = (2026, 1, 1, 0, 0, 0)
# 作ったOSと属性も固定する（既定の値は、実行したOSで変わる）
UNIX = 3
FILE_MODE = 0o100644 << 16
COMPRESS_LEVEL = 9

# ライセンスのフォルダーの中で、zipに入れるもの
FONT_LICENSE = "OFL.txt"
MATERIAL_LICENSES = "materials"
SYMBOL_LICENSES = "symbols"
# zipの中で、材料と記号のライセンスを置くフォルダー
LICENSE_DIRECTORY = "licenses"


class PackagingError(Exception):
    """zipに入れるファイルがそろっていない。"""


def package(
    families: Sequence[Family], version: str, font_dir: Path, license_dir: Path, output_dir: Path
) -> list[Path]:
    """ファミリーの定義の`package`ごとに、zipを1つ作る。

    1つでもファイルが足りなければ、何も作らずに止める。出力先の古いzipは消す。
    """
    members: dict[str, list[Family]] = {}
    for family in families:
        members.setdefault(family.package, []).append(family)
    contents = {
        f"{name}_v{version}.zip": _contents(group, font_dir, license_dir)
        for name, group in members.items()
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    for old in output_dir.glob("*.zip"):
        old.unlink()
    for filename, files in contents.items():
        _write(output_dir / filename, files)
    return [output_dir / filename for filename in contents]


def _contents(families: Sequence[Family], font_dir: Path, license_dir: Path) -> dict[str, Path]:
    """zipの中の名前と、元のファイルの対応。"""
    files = {}
    for family in families:
        for weight in Weight:
            font = font_path(font_dir, family, weight)
            files[font.name] = font
    files[FONT_LICENSE] = license_dir / FONT_LICENSE

    folders = [MATERIAL_LICENSES]
    if any(family.symbols for family in families):
        folders.append(SYMBOL_LICENSES)
    for folder in folders:
        found = [path for path in (license_dir / folder).glob("*") if path.is_file()]
        if not found:
            raise PackagingError(f"ライセンス文がありません: {license_dir / folder}")
        files |= {f"{LICENSE_DIRECTORY}/{folder}/{path.name}": path for path in found}

    missing = sorted(str(path) for path in files.values() if not path.is_file())
    if missing:
        raise PackagingError(
            "zipに入れるファイルがありません（フォントは、先にplejet buildで作ります）\n  "
            + "\n  ".join(missing)
        )
    return files


def _write(path: Path, files: Mapping[str, Path]) -> None:
    with zipfile.ZipFile(path, "w") as zip_file:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, FIXED_DATE_TIME)
            info.create_system = UNIX
            info.external_attr = FILE_MODE
            info.compress_type = zipfile.ZIP_DEFLATED
            zip_file.writestr(info, files[name].read_bytes(), compresslevel=COMPRESS_LEVEL)
