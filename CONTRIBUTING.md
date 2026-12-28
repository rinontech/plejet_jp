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

配布するzipまで、1つのコマンドで作れます。

```sh
uv run plejet all
```

材料の取得と照合、全16ファイルの合成、フォントの検査、zipの作成、zipの検査を順に行います。フォントの検査に落ちた場合は、zipを作りません。材料の取得を除いて、数分で終わります（論理CPU 12の端末で約1分30秒）。

手順を分けて実行することもできます。

```sh
uv run plejet build --family PlejetJP
uv run plejet inspect
uv run plejet package
```

- `plejet build`は、フォントを`build/fonts/`に作ります。`--weight regular`か`--weight bold`で、太さを1つに絞れます。1ファイルに約13〜20秒かかります。複数のファイルは並列に作り、同時に作る数は`--jobs`で指定できます（既定は論理CPUの半分。1件のメモリは約0.5GB）
- `plejet`を同時に2つ起動しないでください。どちらも材料を`.cache/`に取り出し直すため、読み込みに失敗することがあります
- `plejet inspect`は、`build/fonts/`のフォントを読み、公開の条件（字幅、行の高さ、収録文字、記号の収録と混入、合字、名前の重複、ライセンスの表記）を確かめます。`build/packages/`にzipがあれば、入っているファイル、ライセンス文、フォントが`build/fonts/`と同じことも確かめます
- `plejet package`は、全16ファイルがそろっている状態で、zip4つを`build/packages/`に作ります。古いzipは消します。フォントを作り直したら、zipも作り直してください
- どのフォントにも、最後にttfautohintでヒントを付けます（Windowsの表示倍率100%で、小さい文字を読みやすくするため）
- 同じ材料と同じ版からは、同じ内容のフォントができます。zipも、ファイルの並び、日時、属性を固定しています

## ライセンス文

zipに入れるライセンス文は、`licenses/`にあります。

| 場所 | 内容 | 入るzip |
|---|---|---|
| `licenses/OFL.txt` | PlejetJPのフォントのSIL OFL 1.1 | すべて |
| `licenses/materials/` | 材料3つのライセンス原文 | すべて |
| `licenses/symbols/` | 記号の出所の一覧（`SOURCES.md`）と、各ライセンスの原文 | NF版の2つ |

- 原文は、使った版の配布元のものを、内容を変えずに置いています（`.gitattributes`で改行の変換を止めています）
- 材料の版を変えるときは、原文と`SOURCES.md`も確かめ直してください
- ファイルを増減するときは、`src/plejet_jp/inspection/packages.py`の一覧も直してください

## checkコマンド

```sh
uv run python scripts/check.py
```

Ruff（lintと書式）、mypy（型）、pytestを並列に実行し、失敗した部分だけを表示します。書式は`uv run ruff format .`で直せます。テストは材料がなくても動きます。

## CI

GitHub Actionsのワークフローは2つです。

| ワークフロー | 起動 | 内容 |
|---|---|---|
| `check` | ブランチへのpush | checkコマンド |
| `build` | `v*`タグのpush、手動 | checkコマンド、`plejet all`、fontconfigの検査。zipは実行結果のアーティファクト`packages`に7日間残る |

- `v*`タグのときは、タグと`pyproject.toml`の版が一致することも確かめ、最後に下書きのリリースを作ります。公開は手動です。手動の起動では、リリースを作りません
- 手動の起動は、Actionsの画面か`gh workflow run build.yml`で行います。ワークフローのファイルが既定のブランチ（`main`）にないと起動できません
- 材料のzipは、`config/materials.toml`をキーにしてキャッシュします
- fontconfigの検査（`scripts/check_fontconfig.py`）は、`fc-scan`で字幅の種類を読みます。1:2のファミリーは、等幅系（`spacing`が90以上）でなければ失敗します。3:5のファミリーは、字幅の比が2:1でないためfontconfigがプロポーショナルと判定するので、値を表示するだけです
- アクションはコミットのハッシュで固定しています。更新するときは、版のコメントも直してください

## リリース

版の番号は[セマンティックバージョニング](https://semver.org/lang/ja/)に従います。フォント内部の版とzipの名前は、`pyproject.toml`の`version`から決まります。

1. `pyproject.toml`の`version`を直し、`uv lock`を実行します
2. `CHANGELOG.md`に、版、日付、利用者向けの変更点を書きます
3. READMEの特徴、使い方、画像、動作環境が、今回の内容と合っていることを確かめます
4. `uv run python scripts/check.py`と`uv run plejet all`が通ることを確かめます
5. `roadmap/timeline.md`に、リリース準備の行（版と、その時点のプランアセットの版）を追記します
6. コミットして`main`に取り込み、pushします
7. `main`にタグを付けてpushします

   ```sh
   git tag v{版} main
   git push origin v{版}
   ```

8. `build`ワークフローが下書きのリリースを作ります。zip 4つを確かめてから公開します

下書きのリリースができる前にワークフローが失敗し、コミットの修正が必要な場合は、タグを消してから（`git push origin :refs/tags/v{版}`と`git tag -d v{版}`）、直したコミットに付け直します。

## 構成

| 場所 | 内容 |
|---|---|
| `config/materials.toml` | 材料の版、URL、SHA-256、取り出すファイル |
| `config/families.toml` | 8ファミリーの定義 |
| `config/characters.toml` | 字幅と字形の例外 |
| `src/plejet_jp/` | ビルドツール（`plejet`コマンド） |
| `licenses/` | zipに入れるライセンス文と、記号の出所の一覧 |
| `scripts/` | checkコマンドと、CIで使うfontconfigの検査 |
| `.github/workflows/` | CIのワークフロー |
| `tests/` | テスト |
| `roadmap/` | スペックシート、実装計画、タスク、検証項目、変更の記録 |
| `.cache/` | 取得した材料（Gitの対象外） |
| `build/` | ビルドしたフォントとzip（Gitの対象外） |

ビルド用のコードはMITライセンス（`LICENSE`）、できあがるフォントはSIL OFL 1.1（`licenses/OFL.txt`）です。

## コードの方針

- 「何を作るか」は`config/`のTOML、「どう作るか」は`src/`の処理に分けます
- 設定の誤り、SHA-256の不一致は、黙って飛ばさず、その場で止めます
- 完成品の検査（`src/plejet_jp/inspection/`）は、できあがったフォントとzipを読みます。合成と梱包のコードを呼びません（作る側と調べる側で、同じ誤りを共有しないため）
