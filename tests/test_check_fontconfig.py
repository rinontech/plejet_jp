from pathlib import Path

import pytest
from check_fontconfig import check

from plejet_jp.build import font_path
from plejet_jp.settings import Family, Weight, load_families

FAMILIES = load_families(Path(__file__).resolve().parent.parent / "config" / "families.toml")


def make_files(directory: Path, families: tuple[Family, ...]) -> None:
    for family in families:
        for weight in Weight:
            font_path(directory, family, weight).touch()


def scan_like_fontconfig(path: Path) -> int:
    return 0 if path.name.startswith("PlejetJP35") else 90


def test_passes_when_only_three_to_five_fonts_are_proportional(tmp_path: Path) -> None:
    make_files(tmp_path, FAMILIES)

    assert check(FAMILIES, tmp_path, scan_like_fontconfig)


def test_fails_when_one_to_two_font_is_proportional(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    make_files(tmp_path, FAMILIES)

    assert not check(FAMILIES, tmp_path, lambda path: 0)
    output = capsys.readouterr().out
    assert "PlejetJP-Regular.ttf: spacing=0 等幅系と認識されていません" in output
    assert "PlejetJP35-Regular.ttf: spacing=0 対象外" in output


def test_fails_when_font_is_missing(tmp_path: Path) -> None:
    assert not check(FAMILIES, tmp_path, scan_like_fontconfig)
