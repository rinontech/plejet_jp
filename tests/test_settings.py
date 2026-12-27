import shutil
from pathlib import Path

import pytest

from plejet_jp.settings import Ligatures, SettingsError, Weight, load_settings, load_version

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


@pytest.fixture
def config_dir(tmp_path: Path) -> Path:
    return Path(shutil.copytree(CONFIG_DIR, tmp_path / "config"))


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_real_settings_load() -> None:
    settings = load_settings(CONFIG_DIR)

    assert len(settings.materials) == 3
    assert all(set(material.files) == set(Weight) for material in settings.materials)
    assert len(settings.families) == 8
    assert sum(f.ligatures is Ligatures.NONE for f in settings.families) == 4
    assert len(settings.characters.half_width) == 17
    assert 0x259F in settings.characters.keep_height[0]


@pytest.mark.parametrize(
    ("file", "old", "new", "message"),
    [
        ("materials.toml", 'sha256 = "6f', 'sha256 = "zz', "64桁"),
        ("materials.toml", 'id = "plex_sans_jp"', 'id = "jetbrains_mono"', "重複"),
        ("materials.toml", "bold = ", "heavy = ", "足りない項目"),
        ("families.toml", "half = 540\n", "", "足りない項目"),
        ("families.toml", "symbols = false", "symbols = 0", "型が違います"),
        ("families.toml", 'ligatures = "discretionary"', 'ligatures = "always"', "使えません"),
        ("families.toml", 'name = "PlejetJP NF"', 'name = "PlejetJP"', "重複"),
        ("characters.toml", "0xFF5B, 0xFF5D", "0xFF5B, 0xFF5B", "重複"),
        ("characters.toml", "[0x2580, 0x259F]", "[0x259F, 0x2580]", "開始が終了より後"),
        ("characters.toml", "keep_height = [", "keep_hight = [", "知らない項目"),
    ],
)
def test_mistakes_are_rejected(
    config_dir: Path, file: str, old: str, new: str, message: str
) -> None:
    replace_once(config_dir / file, old, new)

    with pytest.raises(SettingsError, match=message):
        load_settings(config_dir)


def test_version_comes_from_the_project_file(tmp_path: Path) -> None:
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nversion = "1.2.3"\n', encoding="utf-8")
    assert load_version(pyproject) == "1.2.3"

    pyproject.write_text('[project]\nversion = "1.2"\n', encoding="utf-8")
    with pytest.raises(SettingsError, match="の形で書きます"):
        load_version(pyproject)
