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
from plejet_jp.inspection.runner import inspect_file, inspect_set
from plejet_jp.materials import MaterialError, fetch
from plejet_jp.settings import Settings, SettingsError, Weight, load_settings, load_version

# このツールはリポジトリの中で使う。設定とキャッシュはリポジトリの直下を基準にする
ROOT = Path(__file__).resolve().parents[2]
PROJECT_FILE = "pyproject.toml"
FONT_DIRECTORY = Path("build", "fonts")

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
)


def main(argv: Sequence[str] | None = None, root: Path = ROOT) -> int:
    options = _parser().parse_args(argv)
    try:
        settings = load_settings(root / "config")
        match options.command:
            case "fetch":
                _fetch(settings, root)
            case "build":
                _build(settings, root, options.family, options.weight)
            case "inspect":
                return 0 if _inspect(settings, root) else 1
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
    commands.add_parser("inspect", help="完成したフォントを検査する")
    return parser


def _fetch(settings: Settings, root: Path) -> Mapping[str, Mapping[Weight, Path]]:
    files = {}
    for material in settings.materials:
        result = fetch(material, root / ".cache")
        status = "取得して照合しました" if result.downloaded else "キャッシュを照合しました"
        print(f"{material.id} {material.version}: {status}")
        files[material.id] = result.files
    return files


def _build(settings: Settings, root: Path, family_name: str | None, weight: str | None) -> None:
    families = [f for f in settings.families if family_name in (None, f.name)]
    if not families:
        names = "、".join(family.name for family in settings.families)
        raise SettingsError(f"ファミリー {family_name!r} はありません（{names}）")
    version = load_version(root / PROJECT_FILE)
    materials = _fetch(settings, root)
    for family in families:
        for item in Weight if weight is None else (Weight(weight),):
            path = build_file(
                family,
                item,
                settings.characters,
                version,
                materials,
                root / FONT_DIRECTORY,
            )
            print(f"{path.relative_to(root)}: {path.stat().st_size / 1_000_000:.1f}MB")


def _inspect(settings: Settings, root: Path) -> bool:
    """問題が1つもなければTrue。"""
    paths = sorted((root / FONT_DIRECTORY).glob("*.ttf"))
    if not paths:
        print(f"エラー: {FONT_DIRECTORY} に、検査するフォントがありません", file=sys.stderr)
        return False
    version = load_version(root / PROJECT_FILE)
    files = _fetch(settings, root)
    materials = {weight: [files[name][weight] for name in COMPLETE_MATERIALS] for weight in Weight}
    symbols = files[SYMBOL_MATERIAL]
    passed = True
    for path in paths:
        problems = inspect_file(path, settings.families, version, materials, symbols)
        print(f"{path.name}: {'問題があります' if problems else '合格'}")
        for problem in problems:
            print(f"  - {problem}")
        passed = passed and not problems
    problems = inspect_set(paths)
    if problems:
        print("全体: 問題があります")
        for problem in problems:
            print(f"  - {problem}")
    return passed and not problems
