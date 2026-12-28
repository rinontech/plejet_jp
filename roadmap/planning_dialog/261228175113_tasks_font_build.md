# PlejetJP 実装項目（tasks）

## Phase 1: 開発環境と材料の取得
Phaseの推奨: Sonnet・high以上
引き継ぎ: Phase 1は実装・検証とも完了（W1-1〜W1-3通過）。次はT2-1（`Opus・high以上`）。材料は`.cache/`に取得済み。
- [x] T1-1 【ユーザー】uvを導入する（`winget install astral-sh.uv`。導入後にVSCodeを再起動する）
- [x] T1-2 【エージェント】プロジェクトの雛形を作る（`pyproject.toml`、`uv.lock`、`.python-version`、`src/plejet_jp/`、`.gitignore`への`.cache/`と`build/`の追加、`LICENSE`）
  - 依存: T1-1
  - 実施: Sonnet・high
- [x] T1-3 【エージェント】checkコマンド（`scripts/check.py`）を作る。Ruff、mypy、pytestを並列に実行し、失敗した部分だけを表示する
  - 依存: T1-2
  - 実施: Sonnet・high
- [x] T1-4 【エージェント】設定の型と読み込み（`settings.py`）と、`materials.toml`・`families.toml`・`characters.toml`を作る
  - 依存: T1-3
  - `families.toml`には8ファミリーすべてを書く
  - 実施: Sonnet・high
- [x] T1-5 【エージェント】材料の取得（`materials.py`）と`plejet fetch`を作る。SHA-256が一致しなければ止める
  - 依存: T1-4
  - 実施: Sonnet・high
- [x] T1-6 【エージェント】`CONTRIBUTING.md`の骨格を作る（受け付け方針、開発環境、セットアップ、checkコマンド、構成）
  - 推奨: Sonnet・medium以上
  - 依存: T1-5
  - 実施: Sonnet・high

## Phase 2: 最初の1ファミリー（PlejetJP）
Phaseの推奨: Opus・high以上
引き継ぎ: Phase 2は実装・検証とも完了（W2-1〜W2-6通過）。次はT3-1（`Opus・high以上`）。
- [x] T2-1 【エージェント】字幅の判定（`widths.py`）を作る
  - 依存: T1-4
  - 実施: Opus・high
- [x] T2-2 【エージェント】供給元の約束（`base.py`）と、JetBrains Monoの供給元を作る。土台の拡大縮小、ヒントの除去、縦を縮めない例外を含む
  - 依存: T1-5, T2-1
  - 実施: Opus・high
- [x] T2-3 【エージェント】IBM Plex Sans JPの供給元を作る。全角の中央寄せ、半角への収め、結合文字の配置を含む
  - 依存: T2-2
  - 実施: Opus・high
- [x] T2-4 【エージェント】全角スペースの供給元を作る
  - 依存: T2-2
  - 実施: Opus・high
- [x] T2-5 【エージェント】合成（`composer.py`）を作る。使わない字形の除去と、結合文字のGDEFへの登録を含む
  - 依存: T2-3, T2-4
  - 実施: Opus・high
- [x] T2-6 【エージェント】合字の`calt`から`dlig`への移動（`features.py`）を作る
  - 依存: T2-5
  - 実施: Opus・high
- [x] T2-7 【エージェント】名前と寸法（`naming.py`・`metrics.py`）を作る。等幅として認識される設定値は、公式の仕様で確かめる
  - 依存: T2-5
  - 実施: Opus・high
- [x] T2-8 【エージェント】組み立て（`recipe.py`）と`plejet build`を作る。種類と太さの指定、日時の固定を含む
  - 依存: T2-6, T2-7
  - 実施: Opus・high
- [x] T2-9 【エージェント】完成品の検査（字幅、収録文字、合字、名前）と`plejet inspect`を作る
  - 依存: T2-8
  - 実施: Opus・high
- [x] T2-10 【エージェント】ヒント付け（`hinting.py`）と、見比べ用の試作を作る。ヒントあり・なしを別の名前で同時に入れられるようにし、12〜16pxを並べた見本のHTMLも作る
  - 依存: T2-9
  - 見比べ用の名前は公開しない
  - 実施: Opus・high
  - メモ: ヒントありは7.8〜8.2MB、なしは4.2MB。見本は`build/hinting_trial/index.html`（`uv run python scripts/hinting_trial.py`で作り直せる）

## Phase 3: 8ファミリーへの展開
Phaseの推奨: Sonnet・high以上
引き継ぎ: 合字を`calt`に残す仕様変更（SPEC v3）に対応済み（T3-7）。W3-9、W3-10は通過。Phase 3は実装・検証とも完了（W3-1〜W3-12通過）。次はPhase 4のT4-1（`Sonnet・high以上`）。
`plejet`を2つ同時に起動すると、材料の上書きで失敗することがある（1回の実行の中では起きない）。
- [x] T3-1 【エージェント】ヒント付けの決定を仕様変更の手順で記録し、スペックシートをv2にして、ビルドの既定に反映する
  - 推奨: Opus・high以上
  - 依存: W2-6
  - 実施: Opus・high
- [x] T3-2 【エージェント】Nerd Fontsの記号の供給元を作る。私用領域とそれ以外の2段の優先順位、Powerline系の引き伸ばし、1.5倍までのはみ出しを含む
  - 推奨: Opus・high以上
  - 依存: T2-5, T3-1
  - 実施: Opus・high
  - メモ: アイコンは、字形ではなく1em四方の枠を基準に縮めて置く（月の満ち欠けなど、組の位置を保つため）。U+EE00〜EE0B（プログレスバーとスピナー）は、つながりとぶれを考えて1マスに収める
- [x] T3-3 【エージェント】NL版の合字の除去を加える
  - 依存: T2-6, T3-1
  - 実施: Sonnet・high
  - メモ: 合字の字形は`aalt`（異体字の呼び出し）から参照されるため、NL版にも残る。合字の機能ではないので消さない（置き換えは起きない）
- [x] T3-4 【エージェント】3:5のファミリーをビルドできるようにする。合成の処理を変えずに、設定だけで作れることを確かめる
  - 依存: T2-8, T3-1
  - 実施: Sonnet・high
  - メモ: 処理は変えていない。違いは`families.toml`の値だけ
- [x] T3-5 【エージェント】検査を8ファミリーに広げる（NFの収録と混入、NLと`zero`、3:5の比、名前の重複、RegularとBoldの組）
  - 依存: T3-2, T3-3, T3-4
  - 実施: Sonnet・high
  - メモ: NFなし版への混入は、記号の文字の有無と、材料の字形との形の比較（拡大縮小と移動は除く）で調べる
- [x] T3-6 【エージェント】全16ファイルの並列ビルドと並列検査を作る
  - 依存: T3-5
  - 実施: Sonnet・high
  - メモ: 論理CPU 12の端末で、全16ファイルのビルドは67秒、検査は19秒（既定の6並列）
- [x] T3-7 【エージェント】合字を`calt`に残す形に、設定、後処理、検査、テストを直す
  - 依存: T3-6
  - 実施: Opus・high

## Phase 4: ライセンスと梱包
Phaseの推奨: Sonnet・high以上
引き継ぎ: Phase 4は実装・検証とも完了（W4-1〜W4-4通過）。次はPhase 5のT5-1（`Sonnet・high以上`）。記号の出所は、Fira Codeを加えて15件（Devicons内のvorillazの分は別に数えない）。
- [x] T4-1 【エージェント】材料3つと、記号の出所ごとのライセンス原文を、使った版の配布元から集める
  - 依存: T3-2
  - 実施: Sonnet・high
  - メモ: 記号の出所は、`license-audit.md`の13件に`extraglyphs`（Hack由来の括弧とプログレスバー）を加えた14件。Devicons内のvorillazの少数の字形は、別のライセンス文にした
- [x] T4-2 【エージェント】記号の出所の一覧（名前、作者、ライセンス、URL、加えた変更）を作る
  - 依存: T4-1
  - 実施: Sonnet・high
  - メモ: `licenses/symbols/SOURCES.md`。W4-3の突き合わせで見る点：Font Logosの版（Nerd Fontsの表は1.3.0、字形フォントは1.4.0）、Weather Iconsの原文（配布元にファイルがなく、Nerd Fontsの同梱はひな形のまま）、Codicons中のGitロゴ（CC BY 3.0）
- [x] T4-3 【エージェント】zip4つの作成（`packaging.py`・`plejet package`）を作る。日時と並びを固定する
  - 依存: T3-6, T4-2
  - 実施: Sonnet・high
  - メモ: zipは`build/packages/`に作る。直下にフォント4つと`OFL.txt`、`licenses/`に材料3つの原文（4つのzip共通）と、NF版だけ記号の一覧と原文。作り直すときは古いzipを消す
- [x] T4-4 【エージェント】zipの検査と`plejet all`を作り、`CONTRIBUTING.md`にビルドの手順を書く
  - 依存: T4-3
  - 実施: Sonnet・high
  - メモ: 実物の材料で`plejet all`が通る（16ファイルとzip4つが合格、約1分30秒）。zipを作り直してもSHA-256は同じ

## Phase 5: CIとREADME
Phaseの推奨: Sonnet・high以上
引き継ぎ: T5-1〜T5-4は完了。W5-1・W5-2は通過。Phase 5は検証まで完了（W5-3通過）。次はT6-1（`Sonnet・high以上`）。READMEは`CHANGELOG.md`にリンクしており、このファイルはT6-1で作る。
- [x] T5-1 【エージェント】CIのワークフローを作る。push時にcheckコマンドを実行する。`v*`タグでは、ビルド、検査、Ubuntuでの等幅の認識の検査、下書きリリースの作成まで行う。手動でも起動でき、その場合はリリースを作らない。材料はキャッシュする
  - 依存: T4-4
  - 実施: Sonnet・high
  - メモ: ワークフローは`check.yml`と`build.yml`。3:5の判定は、fontconfigのソースと実物の字幅からの見込みで、`fc-scan`の実行はW5-2で確かめる
- [x] T5-2 【ユーザー】コミットをpushし、ビルドのワークフローを手動で1回起動する
  - 依存: T5-1
- [x] T5-3 【ユーザー】README用に、エディタで日本語混じりのコードを表示した画像を撮り、`docs/images/`に置く
  - 依存: W3-11
- [x] T5-4 【エージェント】READMEを作る（種類の選び方、入手方法、合字を切り替える設定例、注意事項（3:5がLinuxで等幅フォントとして扱われない場合があることを含む）、非公式であることの表記、ライセンス）。GitHubのAbout欄の文案も出す
  - 依存: W3-11, W3-12, T5-3
  - 実施: Sonnet・high

## Phase 6: 初回リリース
Phaseの推奨: Sonnet・high以上
引き継ぎ: T6-1は完了。次はユーザーのT6-2、T6-3。タグは、`dev`を`main`に取り込んでから、`main`に付ける。タグのpush後にW6-1（`Sonnet・medium以上`）。
- [x] T6-1 【エージェント】リリース準備をする（`CHANGELOG.md`、版`0.1.0`、`CONTRIBUTING.md`のリリース手順、checkコマンドと`plejet all`の確認、`timeline.md`の行）。コミットメッセージと、タグのコマンドを提示して停止する
  - 依存: W5-2, W5-3
  - 実施: Sonnet・?
- [ ] T6-2 【ユーザー】リポジトリを公開に切り替え、About欄を設定する
  - 依存: T6-1
- [ ] T6-3 【ユーザー】コミットし、`v0.1.0`のタグをpushする
  - 依存: T6-2
