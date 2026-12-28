"""テストの中で作る、小さな材料と設定を持つプロジェクト。"""

import hashlib
import io
import shutil
import zipfile
from pathlib import Path

from fontTools.ttLib import TTFont
from sample_fonts import make_japanese_font, make_latin_font, make_symbol_font

REPOSITORY = Path(__file__).resolve().parent.parent


def make_project(root: Path) -> Path:
    """本物の設定のうち、材料だけを小さなフォントに差し替える。"""
    shutil.copytree(REPOSITORY / "config", root / "config")
    shutil.copytree(REPOSITORY / "licenses", root / "licenses")
    (root / "pyproject.toml").write_text('[project]\nversion = "0.1.0"\n', encoding="utf-8")
    fonts = {
        "jetbrains_mono": make_latin_font(),
        "plex_sans_jp": make_japanese_font(),
        "nerd_fonts_symbols": make_symbol_font(),
    }
    tables = [_material(root / f"{name}.zip", name, font) for name, font in fonts.items()]
    (root / "config" / "materials.toml").write_text("\n".join(tables), encoding="utf-8")
    return root


def _material(archive: Path, name: str, font: TTFont) -> str:
    buffer = io.BytesIO()
    font.save(buffer)
    with zipfile.ZipFile(archive, "w") as zip_file:
        zip_file.writestr("font.ttf", buffer.getvalue())
    sha256 = hashlib.sha256(archive.read_bytes()).hexdigest()
    return (
        f'[[material]]\nid = "{name}"\nversion = "1.0"\nurl = "{archive.as_uri()}"\n'
        f'sha256 = "{sha256}"\nfiles = {{ regular = "font.ttf", bold = "font.ttf" }}\n'
    )
