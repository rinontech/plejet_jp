"""完成したフォントのフォルダーを調べ、問題を一覧にする。"""

from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path

from plejet_jp.inspection.coverage import check_coverage
from plejet_jp.inspection.names import (
    STYLES,
    check_license,
    check_monospaced,
    check_names,
    check_style,
)
from plejet_jp.inspection.shaping import check_ligatures, check_slashed_zero
from plejet_jp.inspection.subject import Subject
from plejet_jp.inspection.widths import check_heights, check_shaped_widths, check_widths
from plejet_jp.settings import Family, Weight

CHECKS: Sequence[Callable[[Subject], Iterator[str]]] = (
    check_widths,
    check_shaped_widths,
    check_heights,
    check_coverage,
    check_ligatures,
    check_slashed_zero,
    check_names,
    check_license,
    check_style,
    check_monospaced,
)


def inspect_file(
    path: Path,
    families: Sequence[Family],
    version: str,
    materials: Mapping[Weight, Sequence[Path]],
) -> list[str]:
    """フォント1つの問題の一覧。空なら合格。materialsは、欠けてはならない材料のフォント。"""
    for family in families:
        for weight, (style, *_) in STYLES.items():
            if path.stem == f"{family.file_stem}-{style}":
                subject = Subject.load(path, family, weight, version, materials[weight])
                return [problem for check in CHECKS for problem in check(subject)]
    return ["ファイル名が、どのファミリーの定義にも当たりません"]
