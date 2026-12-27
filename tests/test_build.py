from pathlib import Path

import pytest
from fontTools.ttLib import TTFont
from sample_project import make_project

from plejet_jp.cli import main
from plejet_jp.hinting import AutoHinting


@pytest.fixture
def project(tmp_path: Path) -> Path:
    return make_project(tmp_path)


def built(project: Path, name: str) -> Path:
    return project / "build" / "fonts" / name


def test_build_one_file(project: Path) -> None:
    assert main(["build", "--family", "PlejetJP", "--weight", "bold"], root=project) == 0

    assert [path.name for path in built(project, "").iterdir()] == ["PlejetJP-Bold.ttf"]
    font = TTFont(built(project, "PlejetJP-Bold.ttf"))
    characters = font.getBestCmap()
    widths = {chr(c): font["hmtx"][characters[c]][0] for c in characters}
    # 両方にある「a」と「｛」は、欧文と和文に分かれる
    assert (widths["a"], widths["あ"], widths["｛"], widths["\u3000"]) == (540, 1080, 1080, 1080)
    assert characters[ord("a")] == "a"
    assert font["glyf"][characters[0x3000]].numberOfContours == 4
    assert font["name"].getDebugName(6) == "PlejetJP-Bold"


def test_the_ratio_comes_only_from_the_settings(project: Path) -> None:
    assert main(["build", "--family", "PlejetJP35", "--weight", "regular"], root=project) == 0

    font = TTFont(built(project, "PlejetJP35-Regular.ttf"))
    advances = {advance for advance, _ in font["hmtx"].metrics.values()}
    assert advances == {0, 600, 1000}


def test_builds_are_reproducible(project: Path) -> None:
    arguments = ["build", "--family", "PlejetJP", "--weight", "regular"]
    main(arguments, root=project)
    first = built(project, "PlejetJP-Regular.ttf").read_bytes()
    main(arguments, root=project)

    assert built(project, "PlejetJP-Regular.ttf").read_bytes() == first


def test_fonts_are_hinted_and_only_the_instructions_change(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    arguments = ["build", "--family", "PlejetJP", "--weight", "regular"]
    main(arguments, root=project)
    hinted = TTFont(built(project, "PlejetJP-Regular.ttf"))
    hinted.ensureDecompiled()
    monkeypatch.setattr(AutoHinting, "apply", lambda _, font: font)
    main(arguments, root=project)
    plain = TTFont(built(project, "PlejetJP-Regular.ttf"))

    assert "fpgm" in hinted
    assert "fpgm" not in plain
    assert hinted.getGlyphOrder() == plain.getGlyphOrder()
    assert hinted["hmtx"].metrics == plain["hmtx"].metrics
    assert hinted["name"].getDebugName(5) == "Version 0.1.0"
    assert hinted["head"].modified == plain["head"].modified


def test_unknown_family_stops(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["build", "--family", "PlejetJP XX"], root=project) == 1
    assert "はありません" in capsys.readouterr().err
