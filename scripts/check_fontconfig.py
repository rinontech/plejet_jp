"""Linuxのfontconfigが、ビルドしたフォントを等幅系と認識するかを確かめる。CIのUbuntuで使う。

fontconfigは、収録文字の送り幅から字幅の種類を決める。幅が2つでも比が2:1でなければ
プロポーショナルになるため、3:5のファミリーは必須にせず、判定の値を表示するだけにする。
"""

import io
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from plejet_jp.build import font_path
from plejet_jp.settings import Family, Weight, load_settings

ROOT = Path(__file__).resolve().parent.parent

# fontconfigのspacingの値。プロポーショナル（0）のときは、値そのものが付かない
PROPORTIONAL = 0
MONOSPACE_FAMILY = frozenset({90, 100, 110})  # dual、mono、charcell

Scan = Callable[[Path], int]


def read_spacing(path: Path) -> int:
    completed = subprocess.run(
        ("fc-scan", "--format", "%{spacing}", str(path)),
        stdout=subprocess.PIPE,
        encoding="utf-8",
        check=True,
    )
    return int(completed.stdout.strip() or PROPORTIONAL)


def is_required(family: Family) -> bool:
    """全角が半角のちょうど2倍のファミリーだけは、等幅系と認識されなければならない。"""
    return family.full == family.half * 2


def check(families: tuple[Family, ...], font_dir: Path, scan: Scan) -> bool:
    """ファイルごとの判定を表示し、問題が1つもなければTrue。"""
    passed = True
    for family in families:
        for weight in Weight:
            path = font_path(font_dir, family, weight)
            if not path.is_file():
                print(f"{path.name}: フォントがありません")
                passed = False
                continue
            spacing = scan(path)
            if not is_required(family):
                result = "対象外"
            elif spacing in MONOSPACE_FAMILY:
                result = "合格"
            else:
                result = "等幅系と認識されていません"
                passed = False
            print(f"{path.name}: spacing={spacing} {result}")
    return passed


def main() -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors="replace")
    families = load_settings(ROOT / "config").families
    return 0 if check(families, ROOT / "build" / "fonts", read_spacing) else 1


if __name__ == "__main__":
    sys.exit(main())
