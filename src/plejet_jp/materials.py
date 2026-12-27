"""材料の取得、SHA-256の照合、キャッシュ、必要なファイルの取り出し。"""

import hashlib
import shutil
import urllib.request
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

from plejet_jp.settings import Material, Weight

TIMEOUT_SECONDS = 60


class MaterialError(Exception):
    """材料を取得できない、または中身が設定と一致しない。"""


@dataclass(frozen=True)
class FetchedMaterial:
    downloaded: bool
    files: Mapping[Weight, Path]


def fetch(material: Material, cache_dir: Path) -> FetchedMaterial:
    """照合済みのzipから、太さごとのファイルを取り出す。zipがキャッシュにあれば取得しない。"""
    key = f"{material.id}-{material.version}"
    archive_name = PurePosixPath(unquote(urlsplit(material.url).path)).name
    archive = cache_dir / "downloads" / key / archive_name

    downloaded = not archive.exists()
    if downloaded:
        _download(material, archive)
    else:
        _verify(material, archive, archive)

    return FetchedMaterial(downloaded, _extract(material, archive, cache_dir / "materials" / key))


def _download(material: Material, archive: Path) -> None:
    """照合に通ったものだけを、キャッシュの名前にする。"""
    archive.parent.mkdir(parents=True, exist_ok=True)
    partial = archive.with_name(archive.name + ".part")
    try:
        with (
            urllib.request.urlopen(material.url, timeout=TIMEOUT_SECONDS) as response,
            partial.open("wb") as file,
        ):
            shutil.copyfileobj(response, file)
        _verify(material, partial, archive)
        partial.replace(archive)
    except OSError as error:
        raise MaterialError(f"{material.id}: {material.url} を取得できません: {error}") from error
    finally:
        partial.unlink(missing_ok=True)


def _verify(material: Material, path: Path, archive: Path) -> None:
    with path.open("rb") as file:
        actual = hashlib.file_digest(file, "sha256").hexdigest()
    if actual != material.sha256:
        hint = f"\n  キャッシュが壊れている場合は削除してください: {archive}" * (path == archive)
        raise MaterialError(
            f"{material.id}: SHA-256が一致しません\n"
            f"  設定: {material.sha256}\n  実物: {actual}{hint}"
        )


def _extract(material: Material, archive: Path, directory: Path) -> dict[Weight, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    paths = {
        weight: directory / PurePosixPath(member).name for weight, member in material.files.items()
    }
    try:
        with zipfile.ZipFile(archive) as zip_file:
            # 太さが違っても同じファイルのことがある（記号のフォント）
            for member in set(material.files.values()):
                target = directory / PurePosixPath(member).name
                with zip_file.open(member) as source, target.open("wb") as file:
                    shutil.copyfileobj(source, file)
    except KeyError as error:
        raise MaterialError(f"{material.id}: zipの中にファイルがありません: {error}") from error
    except zipfile.BadZipFile as error:
        raise MaterialError(f"{material.id}: zipを開けません: {error}") from error
    return paths
