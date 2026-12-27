import hashlib
import shutil
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest

from plejet_jp.cli import main
from plejet_jp.materials import MaterialError, fetch
from plejet_jp.settings import Material, Weight

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


@pytest.fixture
def source(tmp_path: Path) -> Path:
    path = tmp_path / "source.zip"
    with zipfile.ZipFile(path, "w") as zip_file:
        zip_file.writestr("fonts/Regular.ttf", b"regular")
        zip_file.writestr("fonts/Bold.ttf", b"bold")
    return path


@pytest.fixture
def material(source: Path) -> Material:
    return Material(
        id="sample",
        version="1.0",
        url=source.as_uri(),
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        files={Weight.REGULAR: "fonts/Regular.ttf", Weight.BOLD: "fonts/Bold.ttf"},
    )


def cached_files(cache: Path) -> list[str]:
    return sorted(path.name for path in cache.rglob("*") if path.is_file())


def test_fetch_extracts_and_reuses_the_cache(
    material: Material, source: Path, tmp_path: Path
) -> None:
    cache = tmp_path / "cache"
    first = fetch(material, cache)
    source.unlink()
    second = fetch(material, cache)

    assert first.downloaded
    assert not second.downloaded
    assert second.files[Weight.REGULAR].read_bytes() == b"regular"
    assert second.files[Weight.BOLD].read_bytes() == b"bold"


def test_wrong_hash_stops_and_leaves_nothing(material: Material, tmp_path: Path) -> None:
    cache = tmp_path / "cache"

    with pytest.raises(MaterialError, match="SHA-256が一致しません"):
        fetch(replace(material, sha256="0" * 64), cache)

    assert cached_files(cache) == []


def test_changed_hash_stops_on_a_cached_archive(material: Material, tmp_path: Path) -> None:
    cache = tmp_path / "cache"
    fetch(material, cache)

    with pytest.raises(MaterialError, match="削除してください"):
        fetch(replace(material, sha256="0" * 64), cache)


def test_unreachable_url_stops(material: Material, source: Path, tmp_path: Path) -> None:
    source.unlink()

    with pytest.raises(MaterialError, match="取得できません"):
        fetch(material, tmp_path / "cache")


def test_missing_member_stops(material: Material, tmp_path: Path) -> None:
    files = {Weight.REGULAR: "fonts/None.ttf", Weight.BOLD: "fonts/Bold.ttf"}

    with pytest.raises(MaterialError, match="zipの中にファイルがありません"):
        fetch(replace(material, files=files), tmp_path / "cache")


def test_command_reports_errors_without_a_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = Path(shutil.copytree(CONFIG_DIR, tmp_path / "config"))
    (config / "materials.toml").write_text("material = []\n", encoding="utf-8")

    assert main(["fetch"], root=tmp_path) == 1
    assert "エラー: materials.toml" in capsys.readouterr().err
