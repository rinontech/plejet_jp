# PlejetJP 検証項目（walk）

## Phase 1: 開発環境と材料の取得
- [x] W1-1 【エージェント】checkコマンドが通る
  - 推奨: Sonnet・low以上
  - 依存: T1-5
  - 実施: Sonnet・medium
- [x] W1-2 【エージェント】`plejet fetch`で実物の材料3つを取得できる。2回目はダウンロードせず、SHA-256を1文字変えた設定では止まる
  - 推奨: Sonnet・medium以上
  - 依存: T1-5
  - 実施: Sonnet・medium
- [x] W1-3 【エージェント】設定ファイルの値が、スペックシートの種類の表、材料の表と一致する
  - 推奨: Sonnet・medium以上
  - 依存: T1-4
  - 実施: Sonnet・medium

## Phase 2: 最初の1ファミリー（PlejetJP）
- [x] W2-1 【エージェント】checkコマンドが通る
  - 推奨: Sonnet・low以上
  - 依存: T2-10
  - 実施: Sonnet・low
- [x] W2-2 【エージェント】`PlejetJP`のRegularとBoldをビルドし、`plejet inspect`が通る
  - 推奨: Sonnet・low以上
  - 依存: T2-9
  - 実施: Sonnet・low
- [x] W2-3 【エージェント】同じファイルを2回ビルドして、SHA-256が一致する（ヒントあり・なしの両方）
  - 推奨: Sonnet・low以上
  - 依存: T2-10
  - 実施: Sonnet・low
- [x] W2-4 【エージェント】画像に描いて、字形の配置を確かめる（全角の中央寄せ、`｛｝`、結合文字の重なり、罫線とブロック要素の上下のつながり、全角スペースの印）
  - 依存: W2-2
  - 実施: Opus・high
  - メモ: 計画どおりの配置を確認。U+0361は1字目だけに弧がかかり、本来の「2字をつなぐ」形にならない。2字の間に置く形に直すことをユーザーが承認。T3-1の仕様変更に含める
- [x] W2-5 【ユーザー】WindowsのVS CodeとWindows Terminalのフォント一覧に出て、日本語混じりのコードと罫線の表が崩れずに見える
  - 依存: W2-4
  - メモ: VS CodeとWindows Terminalで問題なく表示できた（ユーザーの報告）
- [x] W2-6 【ユーザー】表示倍率100%で、ヒントあり・なしの12〜16pxを見比べ、どちらにするか決める
  - 依存: T2-10, W2-5
  - メモ: ヒントありに決定（ユーザー）。T3-1で仕様変更として記録する

## Phase 3: 8ファミリーへの展開
- [x] W3-1 【エージェント】checkコマンドが通る
  - 推奨: Sonnet・low以上
  - 依存: T3-6
  - 実施: Sonnet・high
- [x] W3-2 【エージェント】全16ファイルをビルドし、`plejet inspect`が通る
  - 推奨: Sonnet・low以上
  - 依存: T3-6
  - 実施: Sonnet・high
- [x] W3-3 【エージェント】ビルド時間（10分以内）、字数、ファイルの大きさが、スペックシートの値に収まる
  - 推奨: Sonnet・medium以上
  - 依存: W3-2
  - 実施: Sonnet・high
  - メモ: ビルド67秒（論理CPU 12、6並列）。字形はNFなし16,666、NFあり27,272。大きさはNFなし7.4〜7.8MiB、NFあり10.9〜11.2MiB（10進では11.4〜11.8MB。スペックシートの値はMiBに当たる）
- [x] W3-4 【エージェント】画像に描いて、記号の配置を確かめる（Powerline系のつながり、アイコンの大きさとはみ出し、1:2と3:5の違い）。U+0361が2字の間にかかり、3:5でも`d`や`b`などの背の高い字に触れないことも見る
  - 依存: W3-2
  - 実施: Sonnet・high
  - メモ: 初回は不合格（3:5のBoldで、U+0361の弧がd・b・k・h・l・fの上端に重なる）。弧の下端を欧文の大文字の高さより30以上上にする修正のあと、全16ファイルで再確認して通過。Powerline、アイコン、1:2と3:5の違いは初回から問題なし。W3-1〜W3-2も修正後に再実行して通過
- [x] W3-5 【エージェント】`composer.py`などの処理に、NF・35・NLによる分岐がない
  - 推奨: Sonnet・medium以上
  - 依存: T3-6
  - 実施: Sonnet・high
  - メモ: 分岐はrecipe.py（合成の組み立て）とinspection/（ファミリーごとの期待値）だけ
- [x] W3-6 【ユーザー】Windowsで8ファミリーを同時に入れ、VS Code、JetBrains系IDE、Windows Terminalで区別して選べる。日本語混じりのコード、罫線の表、Powerlineのプロンプトが崩れずに見える
  - 依存: W3-4
  - メモ: VS CodeとWindows Terminalで確認（ユーザーの報告）。IntelliJ IDEAでは、PlejetJP NFとPlejetJP35 NFを設定し、1:2と3:5が問題なく表示できた
- [x] W3-7 【ユーザー】VS Codeで`dlig`を指定すると合字が出る。JetBrains系IDEの「フォントの合字を有効にする」で出るかどうかも確かめる（結果はREADMEに書く）
  - 依存: W3-6
  - メモ: VS Codeのエディターは`"editor.fontLigatures": "'dlig'"`で合字が出る（`true`や引用符なしでは出ない）。統合ターミナルは`terminal.integrated.fontLigatures.featureSettings`に`dlig`を指定すると出る。IntelliJ IDEAは「フォントの合字を有効にする」では、オンでもオフでも合字が出ない。2026.3.2では、タイポグラフィ設定の文字バリアントで「随意合字」を有効にすると出る（ユーザーの報告）。T5-4でREADMEに書く
- W3-8 → W3-12へ移動
- [x] W3-9 【エージェント】checkコマンドが通る
  - 推奨: Sonnet・low以上
  - 依存: T3-7
  - 実施: Sonnet・medium
- [x] W3-10 【エージェント】全16ファイルをビルドし、`plejet inspect`が通る。合字あり版は機能表の合字だけが変わり、NL版は仕様変更の前と同じ内容である
  - 推奨: Sonnet・medium以上
  - 依存: T3-7
  - 実施: Sonnet・medium
  - メモ: 仕様変更の前（7b4af96）のコードで作った16ファイルと比較。合字あり版の8ファイルは、GSUBの機能名（dlig→calt）以外が同じ。NL版の8ファイルはバイト単位で一致
- [x] W3-11 【ユーザー】Windowsで16ファイルを入れ直し、VS Code、IntelliJ IDEA、Windows Terminalで、合字を出す・出さないを切り替えられる。NL版では出ない（切り替え方はREADMEに書く）
  - 依存: W3-10
  - メモ: VS Code、Windows Terminal、IntelliJ IDEA（2026.3.2）のエディターで問題なし（ユーザーの報告）。IntelliJのターミナルは、合字を有効にして再起動しても、PlejetJPとJetBrains Monoのどちらも合字にならない（IDE側の事情。設定画面のプレビューでは両方とも出る）。T5-4でREADMEに書く
- [x] W3-12 【ユーザー】macOSのターミナルとVS Codeで、一覧に等幅フォントとして出て、同じ見本が崩れずに見える。合字を出す・出さないを切り替えられるかも確かめる
  - 依存: W3-10
  - メモ: macOSのVS Code（エディターと統合ターミナル）と純正ターミナルで、表示と合字に問題なし（ユーザーの報告）。Ghostty（検証の対象外）も表示と合字に問題なし。設定ファイルは2か所あり、先に読み込まれるほうに書くと反映された

## Phase 4: ライセンスと梱包
- [x] W4-1 【エージェント】checkコマンドが通る
  - 推奨: Sonnet・low以上
  - 依存: T4-4
  - 実施: Sonnet・low
- [x] W4-2 【エージェント】`plejet all`が最後まで通り、zip4つの検査に合格する
  - 推奨: Sonnet・low以上
  - 依存: T4-4
  - 実施: Sonnet・low
- [x] W4-3 【エージェント】出所の一覧を配布元の原文と突き合わせ、CC BY 4.0、Apache 2.0、OFL 1.1、MITの条件（表示、原文の同梱、変更の明記、予約フォント名）を満たす
  - 推奨: Opus・high以上
  - 依存: T4-2, W4-2
  - 実施: Opus・high
  - メモ: 原文は、材料3つと記号の18件とも配布元と一致。Fira Code由来の記号（U+EE00〜EE0B）の出所と原文が抜けていたので加え、再検証で通過（fix_phase4）。Font Logosは1.4.0で正しい
- [x] W4-4 【ユーザー】zipを1つ展開し、中身とライセンスの一覧に目を通す
  - 依存: W4-3

## Phase 5: CIとREADME
- [x] W5-1 【エージェント】checkコマンドが通る
  - 推奨: Sonnet・low以上
  - 依存: T5-4
  - 実施: Sonnet・low
- [x] W5-2 【エージェント】checkと、手動で起動したビルドのCIが成功している（Ubuntuのfontconfigで、1:2が等幅系と認識される検査を含む）
  - 推奨: Sonnet・low以上
  - 依存: T5-2
  - 実施: Sonnet・low
  - メモ: checkは`f73e520`で成功。手動のビルドは`1c75141`で成功し、1:2の8ファイルは`spacing=90`。その後の変更は`roadmap/`、`docs/`、READMEだけ
- [x] W5-3 【ユーザー】READMEを利用者の立場で読む。開発者向けの情報が混ざらず、特徴、使い方、動作環境が実物と一致する
  - 依存: T5-4

## Phase 6: 初回リリース
- [x] W6-1 【エージェント】タグのCIが成功し、下書きリリースにzip4つがある。フォント内部の版が`0.1.0`である
  - 推奨: Sonnet・medium以上
  - 依存: T6-3
  - 実施: Sonnet・high
  - メモ: `ced26e3`のタグのCIは成功。下書きのzip 4つに入る16ファイルは、すべて`Version 0.1.0`
- [ ] W6-2 【ユーザー】下書きのzipからインストールして表示を確かめ、リリースを公開する
  - 依存: W6-1
