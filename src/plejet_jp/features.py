"""OpenTypeの機能表だけを変える後処理。"""

from collections.abc import Iterator
from typing import Any

from fontTools.ttLib import TTFont

CONTEXTUAL_ALTERNATES = "calt"


class FeatureError(Exception):
    """機能表が、想定した形になっていない。"""


class NoLigatures:
    """合字の機能（calt）を取り除く。使われなくなった字形と処理は、後の除去に任せる。"""

    def apply(self, font: TTFont) -> TTFont:
        table = font["GSUB"].table
        records = table.FeatureList.FeatureRecord
        kept = [i for i, r in enumerate(records) if r.FeatureTag != CONTEXTUAL_ALTERNATES]
        if len(kept) == len(records):
            raise FeatureError("合字の除去には、caltのあるフォントが必要です")
        _keep_features(table, kept)
        return font


def _keep_features(table: Any, kept: list[int]) -> None:
    """keptの番号の機能だけを残し、各言語からの参照番号も直す。"""
    records = table.FeatureList.FeatureRecord
    new_index = {old: new for new, old in enumerate(kept)}
    table.FeatureList.FeatureRecord = [records[old] for old in kept]
    for language in _languages(table):
        language.FeatureIndex = sorted(
            new_index[old] for old in language.FeatureIndex if old in new_index
        )
        # 0xFFFFは「必須の機能なし」
        language.ReqFeatureIndex = new_index.get(language.ReqFeatureIndex, 0xFFFF)


def _languages(table: Any) -> Iterator[Any]:
    for record in table.ScriptList.ScriptRecord:
        if record.Script.DefaultLangSys is not None:
            yield record.Script.DefaultLangSys
        for language in record.Script.LangSysRecord:
            yield language.LangSys
