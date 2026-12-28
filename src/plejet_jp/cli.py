"""コマンド`plejet`の入口。"""

import argparse
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from plejet_jp.build import build_file
from plejet_jp.composer import CompositionError
from plejet_jp.features import FeatureError
from plejet_jp.glyph_sources.base import GlyphSourceError
from plejet_jp.hinting import HintingError
from plejet_jp.inspection.packages import check_packages
from plejet_jp.inspection.runner import inspect_file, inspect_set
from plejet_jp.materials import MaterialError, fetch
from plejet_jp.packaging import PackagingError, package
from plejet_jp.parallel import default_jobs, in_parallel
from plejet_jp.settings import Settings, SettingsError, Weight, load_settings, load_version

# このツールはリポジトリの中で使う。設定とキャッシュはリポジトリの直下を基準にする
ROOT = Path(__file__).resolve().parents[2]
PROJECT_FILE = "pyproject.toml"
FONT_DIRECTORY = Path("build", "fonts")
PACKAGE_DIRECTORY = Path("build", "packages")
LICENSE_DIRECTORY = "licenses"

# 収録文字が1つも欠けてはならない材料
COMPLETE_MATERIALS = ("jetbrains_mono", "plex_sans_jp")
SYMBOL_MATERIAL = "nerd_fonts_symbols"

ERRORS = (
    SettingsError,
    MaterialError,
    GlyphSourceError,
    CompositionError,
    FeatureError,
    HintingError,
    PackagingError,
)


def main(argv: Sequence[str] | None = None, root: Path = ROOT) -> int:
    options = _parser().parse_args(argv)
    try:
        settings = load_settings(root / "config")
        match options.command:
            case "fetch":
                _fetch(settings, root)
            case "build":
                _build(settings, root, options.family, options.weight, options.jobs)
            case "inspect":
                return 0 if _inspect(settings, root) else 1
            case "package":
                _package(settings, root)
            case "all":
                return 0 if _all(settings, root, options.jobs) else 1
    except ERRORS as error:
        print(f"エラー: {error}", file=sys.stderr)
        return 1
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="plejet", description="PlejetJPのビルドツール")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch", help="材料を取得し、SHA-256を照合する")
    build = commands.add_parser("build", help="フォントを合成する")
    build.add_argument("--family", help="ファミリー名（例: PlejetJP）。省くと全ファミリー")
    build.add_argument(
        "--weight", choices=[weight.value for weight in Weight], help="省くとRegularとBold"
    )
    _add_jobs(build)
    commands.add_parser("inspect", help="完成したフォントと、zipがあればzipを検査する")
    commands.add_parser("package", help="配布するzipを作る")
    everything = commands.add_parser("all", help="材料の取得、合成、検査、zip作成を順に行う")
    _add_jobs(everything)
    return parser


def _add_jobs(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--jobs",
        type=_positive,
        default=default_jobs(),
        help="同時に作るファイルの数（既定: 論理CPUの半分）",
    )


def _positive(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("1以上の数を指定します")
    return number


def _fetch(settings: Settings, root: Path) -> Mapping[str, Mapping[Weight, Path]]:
    files = {}
    for material in settings.materials:
        result = fetch(material, root / ".cache")
        status = "取得して照合しました" if result.downloaded else "キャッシュを照合しました"
        print(f"{material.id} {material.version}: {status}")
        files[material.id] = result.files
    return files


def _build(
    settings: Settings, root: Path, family_name: str | None, weight: str | None, jobs: int
) -> None:
    families = [f for f in settings.families if family_name in (None, f.name)]
    if not families:
        names = "、".join(family.name for family in settings.families)
        raise SettingsError(f"ファミリー {family_name!r} はありません（{names}）")
    version = load_version(root / PROJECT_FILE)
    # 材料の取り出しは上書きになるので、ここで1回だけ行い、並列の処理は読むだけにする
    materials = _fetch(settings, root)
    weights = tuple(Weight) if weight is None else (Weight(weight),)
    targets = [
        (family, item, settings.characters, version, materials, root / FONT_DIRECTORY)
        for family in families
        for item in weights
    ]
    for path in in_parallel(build_file, targets, jobs):
        print(f"{path.relative_to(root)}: {path.stat().st_size / 1_000_000:.1f}MB", flush=True)


def _package(settings: Settings, root: Path) -> None:
    paths = package(
        settings.families,
        load_version(root / PROJECT_FILE),
        root / FONT_DIRECTORY,
        root / LICENSE_DIRECTORY,
        root / PACKAGE_DIRECTORY,
    )
    for path in paths:
        print(f"{path.relative_to(root)}: {path.stat().st_size / 1_000_000:.1f}MB")


def _all(settings: Settings, root: Path, jobs: int) -> bool:
    """全ファイルを作り直して、zipまで作る。フォントの検査に落ちたら、zipは作らない。"""
    _build(settings, root, None, None, jobs)
    if not _inspect_fonts(settings, root):
        return False
    _package(settings, root)
    return _inspect_packages(settings, root)


def _inspect(settings: Settings, root: Path) -> bool:
    """問題が1つもなければTrue。"""
    passed = _inspect_fonts(settings, root)
    if not any((root / PACKAGE_DIRECTORY).glob("*.zip")):
        print(f"{PACKAGE_DIRECTORY} にzipがないので、zipは検査しません")
        return passed
    return _inspect_packages(settings, root) and passed


def _inspect_packages(settings: Settings, root: Path) -> bool:
    results = check_packages(
        root / PACKAGE_DIRECTORY,
        settings.families,
        load_version(root / PROJECT_FILE),
        root / FONT_DIRECTORY,
    )
    for name, problems in results.items():
        _report(name, problems)
    return not any(results.values())


def _report(name: str, problems: Sequence[str]) -> None:
    print(f"{name}: {'問題があります' if problems else '合格'}")
    for problem in problems:
        print(f"  - {problem}")


def _inspect_fonts(settings: Settings, root: Path) -> bool:
    paths = sorted((root / FONT_DIRECTORY).glob("*.ttf"))
    if not paths:
        print(f"エラー: {FONT_DIRECTORY} に、検査するフォントがありません", file=sys.stderr)
        return False
    version = load_version(root / PROJECT_FILE)
    files = _fetch(settings, root)
    materials = {weight: [files[name][weight] for name in COMPLETE_MATERIALS] for weight in Weight}
    symbols = files[SYMBOL_MATERIAL]
    passed = True
    targets = [(path, settings.families, version, materials, symbols) for path in paths]
    results = in_parallel(inspect_file, targets, default_jobs())
    for path, problems in zip(paths, results, strict=True):
        _report(path.name, problems)
        passed = passed and not problems
    problems = inspect_set(paths)
    if problems:
        print("全体: 問題があります")
        for problem in problems:
            print(f"  - {problem}")
    return passed and not problems
