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
        _sort_features(table)
        return font


def _sort_features(table: Any) -> None:
    """機能をタグの順に並べ直し（OpenTypeの決まり）、各言語からの参照番号も直す。"""
    records = table.FeatureList.FeatureRecord
    order = sorted(range(len(records)), key=lambda index: records[index].FeatureTag)
    new_index = {old: new for new, old in enumerate(order)}
    table.FeatureList.FeatureRecord = [records[old] for old in order]
    for language in _languages(table):
        language.FeatureIndex = sorted(new_index[old] for old in language.FeatureIndex)
        if language.ReqFeatureIndex != 0xFFFF:
            language.ReqFeatureIndex = new_index[language.ReqFeatureIndex]


def _languages(table: Any) -> Iterator[Any]:
    for record in table.ScriptList.ScriptRecord:
        if record.Script.DefaultLangSys is not None:
            yield record.Script.DefaultLangSys
        for language in record.Script.LangSysRecord:
            yield language.LangSys
