"""1つのフォントファイルのビルド。"""

import io
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

from fontTools.misc.timeTools import epoch_diff
from fontTools.ttLib import TTFont

from plejet_jp.composer import compose
from plejet_jp.naming import style_name
from plejet_jp.recipe import Recipe, make_recipe
from plejet_jp.settings import CharacterRules, Family, Weight

# 同じ材料と同じ版から同じファイルができるように、日時は固定する
FIXED_TIME = int(datetime(2026, 1, 1, tzinfo=UTC).timestamp()) - epoch_diff


def font_path(directory: Path, family: Family, weight: Weight) -> Path:
    return directory / f"{family.file_stem}-{style_name(weight)}.ttf"


def build_file(
    family: Family,
    weight: Weight,
    characters: CharacterRules,
    version: str,
    materials: Mapping[str, Mapping[Weight, Path]],
    directory: Path,
    *,
    hinting: bool = False,
) -> Path:
    data = render(make_recipe(family, weight, characters, version, materials, hinting=hinting))
    path = font_path(directory, family, weight)
    directory.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def render(recipe: Recipe) -> bytes:
    font = compose(recipe.base, recipe.sources)
    for step in recipe.steps:
        font = step.apply(font)
    return _to_bytes(font)


def _to_bytes(font: TTFont) -> bytes:
    font.recalcTimestamp = False
    font["head"].created = font["head"].modified = FIXED_TIME
    buffer = io.BytesIO()
    font.save(buffer)
    return buffer.getvalue()
