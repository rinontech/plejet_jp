"""OpenTypeの機能表だけを変える後処理。"""

from collections.abc import Iterator
from typing import Any

from fontTools.ttLib import TTFont

CONTEXTUAL_ALTERNATES = "calt"
DISCRETIONARY_LIGATURES = "dlig"


class FeatureError(Exception):
    """機能表が、想定した形になっていない。"""


class DiscretionaryLigatures:
    """合字を、既定で働くcaltから、指定したときだけ働くdligへ移す。"""

    def apply(self, font: TTFont) -> TTFont:
        table = font["GSUB"].table
        tags = {record.FeatureTag for record in table.FeatureList.FeatureRecord}
        if CONTEXTUAL_ALTERNATES not in tags or DISCRETIONARY_LIGATURES in tags:
            raise FeatureError("合字の移動には、caltがあり、dligがないフォントが必要です")
        for record in table.FeatureList.FeatureRecord:
            if record.FeatureTag == CONTEXTUAL_ALTERNATES:
                record.FeatureTag = DISCRETIONARY_LIGATURES
        records = table.FeatureList.FeatureRecord
        # OpenTypeの決まりで、機能はタグの順に並べる
        _arrange_features(table, sorted(range(len(records)), key=lambda i: records[i].FeatureTag))
        return font


class NoLigatures:
    """合字の機能（calt）を取り除く。使われなくなった字形と処理は、後の除去に任せる。"""

    def apply(self, font: TTFont) -> TTFont:
        table = font["GSUB"].table
        records = table.FeatureList.FeatureRecord
        kept = [i for i, r in enumerate(records) if r.FeatureTag != CONTEXTUAL_ALTERNATES]
        if len(kept) == len(records):
            raise FeatureError("合字の除去には、caltのあるフォントが必要です")
        _arrange_features(table, kept)
        return font


def _arrange_features(table: Any, order: list[int]) -> None:
    """機能を、order（今の番号の並び）のとおりにする。各言語からの参照番号も直す。

    orderにない機能は取り除く。
    """
    records = table.FeatureList.FeatureRecord
    new_index = {old: new for new, old in enumerate(order)}
    table.FeatureList.FeatureRecord = [records[old] for old in order]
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
