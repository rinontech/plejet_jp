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


@pytest.mark.parametrize(
    ("family", "file_stem"),
    [
        ("PlejetJP35", "PlejetJP35"),
        ("PlejetJP35 NF", "PlejetJP35NF"),
        ("PlejetJP35 NL", "PlejetJP35NL"),
        ("PlejetJP35 NL NF", "PlejetJP35NLNF"),
    ],
)
def test_the_ratio_comes_only_from_the_settings(project: Path, family: str, file_stem: str) -> None:
    assert main(["build", "--family", family, "--weight", "regular"], root=project) == 0

    font = TTFont(built(project, f"{file_stem}-Regular.ttf"))
    advances = {advance for advance, _ in font["hmtx"].metrics.values()}
    assert advances == {0, 600, 1000}
    # 欧文は縮めない
    a = font["glyf"][font.getBestCmap()[ord("a")]]
    assert (a.xMin, a.yMin, a.xMax, a.yMax) == (100, 0, 500, 550)


def test_symbols_win_only_in_the_private_use_area(project: Path) -> None:
    assert main(["build", "--family", "PlejetJP NF", "--weight", "regular"], root=project) == 0

    font = TTFont(built(project, "PlejetJPNF-Regular.ttf"))
    characters = font.getBestCmap()
    # 「→」と U+E0B0 は、欧文と記号の両方にある
    assert characters[ord("→")] == "arrowright"
    separator = font["glyf"][characters[0xE0B0]]
    assert (separator.xMin, separator.xMax) == (-30, 540)
    assert 0x2630 in characters
    assert "Nerd Fonts" in font["name"].getDebugName(0)


def test_ligatures_stay_in_calt(project: Path) -> None:
    assert main(["build", "--family", "PlejetJP", "--weight", "regular"], root=project) == 0

    font = TTFont(built(project, "PlejetJP-Regular.ttf"))
    tags = {record.FeatureTag for record in font["GSUB"].table.FeatureList.FeatureRecord}
    assert "calt" in tags
    assert "equal_greater.liga" in font.getGlyphOrder()


def test_nl_families_have_no_ligatures(project: Path) -> None:
    assert main(["build", "--family", "PlejetJP NL", "--weight", "regular"], root=project) == 0

    font = TTFont(built(project, "PlejetJPNL-Regular.ttf"))
    tags = {record.FeatureTag for record in font["GSUB"].table.FeatureList.FeatureRecord}
    assert not {"calt", "dlig"} & tags
    assert {"zero", "ss01"} <= tags
    assert "equal_greater.liga" not in font.getGlyphOrder()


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


def test_parallel_build_makes_the_same_files(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    names = ["PlejetJP-Regular.ttf", "PlejetJP-Bold.ttf"]
    arguments = ["build", "--family", "PlejetJP"]
    assert main([*arguments, "--jobs", "1"], root=project) == 0
    serial = [built(project, name).read_bytes() for name in names]
    assert main([*arguments, "--jobs", "2"], root=project) == 0

    assert [built(project, name).read_bytes() for name in names] == serial
    # 検査も並列で行い、ファイル名の順に表示する（小さな材料なので不合格）
    capsys.readouterr()
    assert main(["inspect"], root=project) == 1
    out = capsys.readouterr().out
    assert out.index("PlejetJP-Bold.ttf:") < out.index("PlejetJP-Regular.ttf:")


def test_errors_in_parallel_builds_are_reported(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    families = project / "config" / "families.toml"
    text = families.read_text(encoding="utf-8").replace("half = 540", "half = 541", 1)
    families.write_text(text, encoding="utf-8")

    assert main(["build", "--family", "PlejetJP", "--jobs", "2"], root=project) == 1
    assert "半角と一致しません" in capsys.readouterr().err


def test_jobs_must_be_positive(project: Path) -> None:
    with pytest.raises(SystemExit):
        main(["build", "--jobs", "0"], root=project)


def test_unknown_family_stops(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["build", "--family", "PlejetJP XX"], root=project) == 1
    assert "はありません" in capsys.readouterr().err
