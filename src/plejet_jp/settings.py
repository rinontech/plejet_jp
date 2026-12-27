"""設定ファイル（TOML）の読み込みと型。欠け、綴りの誤り、重複はここで止める。"""

import re
import tomllib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any


class SettingsError(Exception):
    """設定ファイルの内容に誤りがある。"""


class Weight(Enum):
    REGULAR = "regular"
    BOLD = "bold"


class Ligatures(Enum):
    DISCRETIONARY = "discretionary"
    NONE = "none"


@dataclass(frozen=True)
class Material:
    id: str
    version: str
    url: str
    sha256: str
    files: Mapping[Weight, str]
    """太さごとの、zipの中で取り出すファイルのパス。"""


@dataclass(frozen=True)
class Family:
    name: str
    file_stem: str
    half: int
    full: int
    latin_scale: float
    symbols: bool
    ligatures: Ligatures
    package: str


@dataclass(frozen=True)
class CharacterRules:
    latin_excluded: frozenset[int]
    half_width: frozenset[int]
    keep_height: tuple[range, ...]


@dataclass(frozen=True)
class Settings:
    materials: tuple[Material, ...]
    families: tuple[Family, ...]
    characters: CharacterRules


def load_settings(config_dir: Path) -> Settings:
    return Settings(
        materials=load_materials(config_dir / "materials.toml"),
        families=load_families(config_dir / "families.toml"),
        characters=load_character_rules(config_dir / "characters.toml"),
    )


def load_materials(path: Path) -> tuple[Material, ...]:
    materials = tuple(_material(table, where) for table, where in _tables(path, "material"))
    _require_unique((m.id for m in materials), f"{path.name}: id")
    return materials


def load_families(path: Path) -> tuple[Family, ...]:
    families = tuple(_family(table, where) for table, where in _tables(path, "family"))
    _require_unique((f.name for f in families), f"{path.name}: name")
    _require_unique((f.file_stem for f in families), f"{path.name}: file_stem")
    return families


def load_character_rules(path: Path) -> CharacterRules:
    data = _read(path)
    _require_keys(data, {"latin_excluded", "half_width", "keep_height"}, path.name)
    keep_height = []
    for pair in _get(data, "keep_height", list, path.name):
        if not (isinstance(pair, list) and len(pair) == 2 and all(type(v) is int for v in pair)):
            raise SettingsError(f"{path.name}: keep_height は [開始, 終了] の並びで書きます")
        if pair[0] > pair[1]:
            raise SettingsError(f"{path.name}: keep_height の開始が終了より後です")
        keep_height.append(range(pair[0], pair[1] + 1))
    return CharacterRules(
        latin_excluded=_codepoints(data, "latin_excluded", path.name),
        half_width=_codepoints(data, "half_width", path.name),
        keep_height=tuple(keep_height),
    )


def load_version(pyproject: Path) -> str:
    """版の正本はpyproject.toml。"""
    project = _read(pyproject).get("project")
    version = project.get("version") if isinstance(project, dict) else None
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SettingsError(f"{pyproject.name}: project.version は 1.2.3 の形で書きます")
    return version


def _material(table: dict[str, Any], where: str) -> Material:
    _require_keys(table, {"id", "version", "url", "sha256", "files"}, where)
    material_id = _get(table, "id", str, where)
    if not re.fullmatch(r"[a-z0-9_]+", material_id):
        raise SettingsError(f"{where}: id は英小文字、数字、_ で書きます")
    sha256 = _get(table, "sha256", str, where)
    if not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise SettingsError(f"{where}: sha256 は64桁の小文字の16進数で書きます")
    files = _get(table, "files", dict, where)
    _require_keys(files, {weight.value for weight in Weight}, f"{where}.files")
    return Material(
        id=material_id,
        version=_get(table, "version", str, where),
        url=_get(table, "url", str, where),
        sha256=sha256,
        files={weight: _get(files, weight.value, str, f"{where}.files") for weight in Weight},
    )


def _family(table: dict[str, Any], where: str) -> Family:
    keys = {"name", "file_stem", "half", "full", "latin_scale", "symbols", "ligatures", "package"}
    _require_keys(table, keys, where)
    ligatures = _get(table, "ligatures", str, where)
    if ligatures not in {item.value for item in Ligatures}:
        raise SettingsError(f"{where}: ligatures の値 {ligatures!r} は使えません")
    half = _get(table, "half", int, where)
    full = _get(table, "full", int, where)
    latin_scale = _get(table, "latin_scale", float, where)
    if not 0 < half < full or latin_scale <= 0:
        raise SettingsError(f"{where}: half、full、latin_scale の大きさが不正です")
    return Family(
        name=_get(table, "name", str, where),
        file_stem=_get(table, "file_stem", str, where),
        half=half,
        full=full,
        latin_scale=latin_scale,
        symbols=_get(table, "symbols", bool, where),
        ligatures=Ligatures(ligatures),
        package=_get(table, "package", str, where),
    )


def _read(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as file:
            return tomllib.load(file)
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise SettingsError(f"{path.name} を読み込めません: {error}") from error


def _tables(path: Path, key: str) -> list[tuple[dict[str, Any], str]]:
    data = _read(path)
    _require_keys(data, {key}, path.name)
    tables = _get(data, key, list, path.name)
    if not tables or not all(isinstance(table, dict) for table in tables):
        raise SettingsError(f"{path.name}: [[{key}]] を1件以上書きます")
    return [(table, f"{path.name} の{i}件目") for i, table in enumerate(tables, start=1)]


def _require_keys(table: Mapping[str, Any], expected: set[str], where: str) -> None:
    missing = sorted(expected - table.keys())
    unknown = sorted(table.keys() - expected)
    if missing or unknown:
        raise SettingsError(f"{where}: 足りない項目 {missing}、知らない項目 {unknown}")


def _get[T](table: Mapping[str, Any], key: str, kind: type[T], where: str) -> T:
    value = table[key]
    # boolはintの一種なので、isinstanceではなく型そのもので比べる
    if type(value) is not kind:
        raise SettingsError(f"{where}: {key} の型が違います（{kind.__name__} が必要）")
    return value


def _codepoints(table: Mapping[str, Any], key: str, where: str) -> frozenset[int]:
    values = _get(table, key, list, where)
    if not all(type(v) is int and 0 <= v <= 0x10FFFF for v in values):
        raise SettingsError(f"{where}: {key} はコードポイントの並びで書きます")
    _require_unique(values, f"{where}: {key}")
    return frozenset(values)


def _require_unique(values: Iterable[object], where: str) -> None:
    seen: set[object] = set()
    for value in values:
        if value in seen:
            raise SettingsError(f"{where} が重複しています: {value}")
        seen.add(value)
