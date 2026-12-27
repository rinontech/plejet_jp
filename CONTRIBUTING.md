# 開発に参加する

不具合の報告はIssueで受け付けます。プルリクエストは、事前にIssueで相談してください。

## 開発環境

- [uv](https://docs.astral.sh/uv/) 0.14系（Windowsでは`winget install astral-sh.uv`）
- Python 3.13（`.python-version`に従い、uvが用意します）

FontForgeやttfautohintを別に入れる必要はありません。依存する版は`pyproject.toml`と`uv.lock`で固定しています。

## セットアップ

```sh
uv sync
uv run plejet fetch
```

`plejet fetch`は、材料のフォント（JetBrains Mono、IBM Plex Sans JP、Nerd Fontsの記号）を各公式リポジトリのGitHub Releasesから取得し、SHA-256を照合して`.cache/`に置きます。IBM Plexのzipは約317MBあります。

- 2回目からはダウンロードせず、キャッシュを照合して使います
- SHA-256が一致しなければ止まります。キャッシュが壊れた場合は、表示されたファイルを削除して実行し直してください
- 材料の版、URL、SHA-256は`config/materials.toml`にあります

## ビルドと検査

```sh
uv run plejet build --family PlejetJP
uv run plejet inspect
```

- `plejet build`は、フォントを`build/fonts/`に作ります。`--weight regular`か`--weight bold`で、太さを1つに絞れます。1ファイルに約13〜20秒かかります。複数のファイルは並列に作り、同時に作る数は`--jobs`で指定できます（既定は論理CPUの半分。1件のメモリは約0.5GB）
- `plejet`を同時に2つ起動しないでください。どちらも材料を`.cache/`に取り出し直すため、読み込みに失敗することがあります
- `plejet inspect`は、`build/fonts/`のフォントを読み、公開の条件（字幅、行の高さ、収録文字、記号の収録と混入、合字、名前の重複、ライセンスの表記）を確かめます
- どのフォントにも、最後にttfautohintでヒントを付けます（Windowsの表示倍率100%で、小さい文字を読みやすくするため）
- 同じ材料と同じ版からは、同じ内容のファイルができます（日時は固定しています）

## checkコマンド

```sh
uv run python scripts/check.py
```

Ruff（lintと書式）、mypy（型）、pytestを並列に実行し、失敗した部分だけを表示します。書式は`uv run ruff format .`で直せます。テストは材料がなくても動きます。

## 構成

| 場所 | 内容 |
|---|---|
| `config/materials.toml` | 材料の版、URL、SHA-256、取り出すファイル |
| `config/families.toml` | 8ファミリーの定義 |
| `config/characters.toml` | 字幅と字形の例外 |
| `src/plejet_jp/` | ビルドツール（`plejet`コマンド） |
| `scripts/check.py` | checkコマンド |
| `tests/` | テスト |
| `roadmap/` | スペックシート、実装計画、タスク、検証項目、変更の記録 |
| `.cache/` | 取得した材料（Gitの対象外） |
| `build/` | ビルドしたフォント（Gitの対象外） |

ビルド用のコードはMITライセンス（`LICENSE`）です。

## コードの方針

- 「何を作るか」は`config/`のTOML、「どう作るか」は`src/`の処理に分けます
- 設定の誤り、SHA-256の不一致は、黙って飛ばさず、その場で止めます
- 完成品の検査（`src/plejet_jp/inspection/`）は、フォントファイルだけを読みます。合成のコードを呼びません（作る側と調べる側で、同じ誤りを共有しないため）
