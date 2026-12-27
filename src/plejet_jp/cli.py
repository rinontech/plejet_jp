"""コマンド`plejet`の入口。"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from plejet_jp.materials import MaterialError, fetch
from plejet_jp.settings import SettingsError, load_settings

# このツールはリポジトリの中で使う。設定とキャッシュはリポジトリの直下を基準にする
ROOT = Path(__file__).resolve().parents[2]


def main(argv: Sequence[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(prog="plejet", description="PlejetJPのビルドツール")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch", help="材料を取得し、SHA-256を照合する")
    parser.parse_args(argv)

    try:
        _fetch(root)
    except (SettingsError, MaterialError) as error:
        print(f"エラー: {error}", file=sys.stderr)
        return 1
    return 0


def _fetch(root: Path) -> None:
    for material in load_settings(root / "config").materials:
        result = fetch(material, root / ".cache")
        status = "取得して照合しました" if result.downloaded else "キャッシュを照合しました"
        print(f"{material.id} {material.version}: {status}")
