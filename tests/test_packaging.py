import re
import shutil
import zipfile
from pathlib import Path

import pytest
from sample_project import REPOSITORY, make_project

from plejet_jp import cli
from plejet_jp.cli import main
from plejet_jp.inspection.packages import LICENSES, SYMBOL_LICENSES, check_packages
from plejet_jp.naming import (
    COPYRIGHT,
    IBM_PLEX_COPYRIGHT,
    JETBRAINS_MONO_COPYRIGHT,
    NERD_FONTS_COPYRIGHT,
)
from plejet_jp.settings import load_families

PACKAGES = [
    "PlejetJP_NF_v0.1.0.zip",
    "PlejetJP_NL_NF_v0.1.0.zip",
    "PlejetJP_NL_v0.1.0.zip",
    "PlejetJP_v0.1.0.zip",
]


@pytest.fixture(scope="module")
def built_project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """全16ファイルをビルド済みのプロジェクト。ビルドは1回だけ行う。"""
    root = make_project(tmp_path_factory.mktemp("built"))
    assert main(["build", "--jobs", "1"], root=root) == 0
    return root


@pytest.fixture
def project(built_project: Path, tmp_path: Path) -> Path:
    return shutil.copytree(built_project, tmp_path / "project")


def packages(project: Path) -> Path:
    return project / "build" / "packages"


def names_in(project: Path, package: str) -> list[str]:
    with zipfile.ZipFile(packages(project) / package) as zip_file:
        return zip_file.namelist()


def test_each_package_has_both_ratios_and_its_licenses(project: Path) -> None:
    assert main(["package"], root=project) == 0

    assert sorted(path.name for path in packages(project).iterdir()) == PACKAGES
    names = names_in(project, "PlejetJP_NL_v0.1.0.zip")
    assert names == sorted(names)
    assert [name for name in names if name.endswith(".ttf")] == [
        "PlejetJP35NL-Bold.ttf",
        "PlejetJP35NL-Regular.ttf",
        "PlejetJPNL-Bold.ttf",
        "PlejetJPNL-Regular.ttf",
    ]
    assert "OFL.txt" in names
    assert len([name for name in names if name.startswith("licenses/materials/")]) == 3
    assert not [name for name in names if name.startswith("licenses/symbols/")]
    symbol_files = {f"licenses/symbols/{p.name}" for p in (project / "licenses/symbols").iterdir()}
    assert symbol_files <= set(names_in(project, "PlejetJP_NL_NF_v0.1.0.zip"))


def test_packages_are_reproducible(project: Path) -> None:
    assert main(["package"], root=project) == 0
    first = {name: (packages(project) / name).read_bytes() for name in PACKAGES}
    for path in (project / "licenses").rglob("*.txt"):
        path.touch()

    assert main(["package"], root=project) == 0

    assert {name: (packages(project) / name).read_bytes() for name in PACKAGES} == first
    with zipfile.ZipFile(packages(project) / PACKAGES[0]) as zip_file:
        assert {(i.date_time, i.create_system) for i in zip_file.infolist()} == {
            ((2026, 1, 1, 0, 0, 0), 3)
        }


def test_old_packages_are_removed(project: Path) -> None:
    packages(project).mkdir(parents=True)
    (packages(project) / "PlejetJP_v0.0.9.zip").write_bytes(b"old")

    assert main(["package"], root=project) == 0

    assert sorted(path.name for path in packages(project).iterdir()) == PACKAGES


@pytest.mark.parametrize(
    "missing",
    ["build/fonts/PlejetJP35NL-Bold.ttf", "licenses/OFL.txt", "licenses/materials"],
)
def test_a_missing_file_stops_without_packages(
    project: Path, capsys: pytest.CaptureFixture[str], missing: str
) -> None:
    path = project / missing
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()

    assert main(["package"], root=project) == 1

    assert "ありません" in capsys.readouterr().err
    assert not packages(project).exists()


def checked(project: Path) -> dict[str, list[str]]:
    families = load_families(project / "config" / "families.toml")
    return check_packages(packages(project), families, "0.1.0", project / "build" / "fonts")


def rewrite(path: Path, removed: str = "", added: str = "") -> None:
    with zipfile.ZipFile(path) as zip_file:
        contents = {name: zip_file.read(name) for name in zip_file.namelist() if name != removed}
    if added:
        contents[added] = b"x"
    with zipfile.ZipFile(path, "w") as zip_file:
        for name, data in contents.items():
            zip_file.writestr(name, data)


def test_packages_pass_the_inspection(project: Path) -> None:
    assert main(["package"], root=project) == 0

    assert checked(project) == {name: [] for name in PACKAGES}


def test_every_license_in_the_repository_is_required() -> None:
    """licenses/に足したファイルは、検査の一覧にも足す。"""
    directory = REPOSITORY / "licenses"
    files = {path.relative_to(directory).as_posix() for path in directory.rglob("*.*")}

    assert {"OFL.txt" if f == "OFL.txt" else f"licenses/{f}" for f in files} == set(
        LICENSES + SYMBOL_LICENSES
    )


@pytest.mark.parametrize(
    ("package", "removed", "added", "expected"),
    [
        ("PlejetJP_v0.1.0.zip", "OFL.txt", "", "OFL.txtがありません"),
        ("PlejetJP_NF_v0.1.0.zip", "licenses/symbols/codicons.txt", "", "codicons.txtがありません"),
        ("PlejetJP_v0.1.0.zip", "PlejetJP-Bold.ttf", "", "PlejetJP-Bold.ttfがありません"),
        ("PlejetJP_v0.1.0.zip", "", "licenses/symbols/SOURCES.md", "入るはずのないファイル"),
        ("PlejetJP_v0.1.0.zip", "", "PlejetJPNF-Bold.ttf", "入るはずのないファイル"),
    ],
)
def test_wrong_contents_are_found(
    project: Path, package: str, removed: str, added: str, expected: str
) -> None:
    assert main(["package"], root=project) == 0
    rewrite(packages(project) / package, removed, added)

    problems = checked(project)

    assert any(expected in problem for problem in problems[package]), problems[package]


def test_stale_and_missing_packages_are_found(project: Path) -> None:
    assert main(["package"], root=project) == 0
    (project / "build" / "fonts" / "PlejetJP-Bold.ttf").write_bytes(b"rebuilt")
    (packages(project) / "PlejetJP_NL_v0.1.0.zip").rename(
        packages(project) / "PlejetJP_NL_v0.0.9.zip"
    )

    problems = checked(project)

    assert problems["PlejetJP_v0.1.0.zip"] == ["PlejetJP-Bold.ttfが、ビルドしたフォントと違います"]
    assert problems["PlejetJP_NL_v0.1.0.zip"] == ["zipがありません"]
    assert problems["PlejetJP_NL_v0.0.9.zip"]


def test_all_does_not_package_fonts_that_fail(project: Path) -> None:
    # 小さな材料のフォントは、公開の条件を満たさない
    assert main(["all", "--jobs", "1"], root=project) == 1

    assert not packages(project).exists()


def test_all_builds_and_packages(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    shutil.rmtree(project / "build")
    monkeypatch.setattr(cli, "_inspect_fonts", lambda settings, root: True)

    assert main(["all", "--jobs", "1"], root=project) == 0

    assert sorted(path.name for path in packages(project).iterdir()) == PACKAGES
    assert "PlejetJP_NL_NF_v0.1.0.zip: 合格" in capsys.readouterr().out


def test_inspect_checks_packages_when_they_exist(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cli, "_inspect_fonts", lambda settings, root: True)
    assert main(["inspect"], root=project) == 0
    assert "zipは検査しません" in capsys.readouterr().out

    assert main(["package"], root=project) == 0
    rewrite(packages(project) / "PlejetJP_v0.1.0.zip", removed="OFL.txt")

    assert main(["inspect"], root=project) == 1


def test_the_font_license_has_every_copyright_notice() -> None:
    text = (REPOSITORY / "licenses" / "OFL.txt").read_text(encoding="utf-8")

    for notice in (
        COPYRIGHT,
        JETBRAINS_MONO_COPYRIGHT,
        IBM_PLEX_COPYRIGHT,
        NERD_FONTS_COPYRIGHT,
    ):
        assert notice in text
    assert "SIL OPEN FONT LICENSE Version 1.1" in text


def test_the_symbol_sources_list_links_to_every_license() -> None:
    directory = REPOSITORY / "licenses" / "symbols"
    text = (directory / "SOURCES.md").read_text(encoding="utf-8")
    linked = set(re.findall(r"\]\(([^)]+)\)", text))

    assert linked == {path.name for path in directory.glob("*.txt")}
    sections = text.split("\n## ")[2:]
    for section in sections:
        for label in ("作者", "ライセンス", "URL", "版", "ライセンス文", "Nerd Fontsが加えた変更"):
            assert f"\n- {label}：" in section, section.splitlines()[0]
