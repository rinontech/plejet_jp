"""配布するzipの検査。

zipに何が入っているべきかは、梱包のコードと別に、ここに書く。
"""

import zipfile
from collections.abc import Sequence
from pathlib import Path

from plejet_jp.inspection.names import STYLES
from plejet_jp.settings import Family

# どのzipにも入れるライセンス文
LICENSES = (
    "OFL.txt",
    "licenses/materials/ibm_plex_sans_jp_license.txt",
    "licenses/materials/jetbrains_mono_ofl.txt",
    "licenses/materials/nerd_fonts_license.txt",
)
# NF版のzipだけに入れる、記号の出所の一覧と、各ライセンスの原文
SYMBOL_LICENSES = tuple(
    f"licenses/symbols/{name}"
    for name in (
        "SOURCES.md",
        "apache_2.0.txt",
        "cc_by_3.0.txt",
        "cc_by_4.0.txt",
        "codicons.txt",
        "devicon.txt",
        "devicons_vorillaz.txt",
        "extraglyphs_hack.txt",
        "fira_code.txt",
        "font_awesome.txt",
        "font_awesome_extension.txt",
        "font_logos.txt",
        "iec_power_symbols.txt",
        "material_design_icons.txt",
        "octicons.txt",
        "pomicons.txt",
        "powerline_extra.txt",
        "powerline_symbols.txt",
        "seti_ui.txt",
        "weather_icons.txt",
    )
)


def check_packages(
    package_dir: Path, families: Sequence[Family], version: str, font_dir: Path
) -> dict[str, list[str]]:
    """zipのファイル名と、その問題の一覧。問題の一覧が空なら合格。"""
    members: dict[str, list[Family]] = {}
    for family in families:
        members.setdefault(f"{family.package}_v{version}.zip", []).append(family)
    results = {
        name: _check_package(package_dir / name, group, font_dir) for name, group in members.items()
    }
    for path in sorted(package_dir.glob("*.zip")):
        if path.name not in results:
            results[path.name] = ["ファミリーの定義と版から作られるzipではありません"]
    return results


def _check_package(path: Path, families: Sequence[Family], font_dir: Path) -> list[str]:
    if not path.is_file():
        return ["zipがありません"]
    fonts = {
        f"{family.file_stem}-{style}.ttf" for family in families for style, *_ in STYLES.values()
    }
    licenses = set(LICENSES)
    if any(family.symbols for family in families):
        licenses |= set(SYMBOL_LICENSES)

    try:
        with zipfile.ZipFile(path) as zip_file:
            names = set(zip_file.namelist())
            problems = [f"{name}がありません" for name in sorted((fonts | licenses) - names)]
            problems += [
                f"入るはずのないファイルがあります: {name}"
                for name in sorted(names - fonts - licenses)
            ]
            problems += [
                f"{name}が空です"
                for name in sorted(licenses & names)
                if not zip_file.getinfo(name).file_size
            ]
            for name in sorted(fonts & names):
                built = font_dir / name
                if not built.is_file() or zip_file.read(name) != built.read_bytes():
                    problems.append(f"{name}が、ビルドしたフォントと違います")
    except zipfile.BadZipFile as error:
        return [f"zipを開けません: {error}"]
    return problems
