# PlejetJP

JetBrains Mono（欧文）とIBM Plex Sans JP（和文）を1つに合成した、コードエディタとターミナル向けの日本語プログラミングフォントです。「プレジェット ジェイピー」と読みます。

![PlejetJPで日本語混じりの文章を表示した画面](docs/images/screenshot_2026-12-28_173853.png)

## 特徴

- **欧文も和文も、そろった幅で並びます**。半角と全角の比は、1:2と3:5から選べます
- **合字を使うかどうかを選べます**。アプリの設定で切り替えられ、合字の機能を持たない版（NL）もあります
- **ターミナルのアイコンも表示できます**。NF版は、Nerd Fontsの記号を収録しています
- **全角スペースが見えます**。四隅のかぎ形の印で表示します
- **小さい文字も読みやすいように調整しています**。すべての版にヒント付けをしています

太さは、どの版もRegularとBoldの2つです。

## 種類の選び方

次の3つで選びます。アプリのフォント一覧には、表の名前で表示されます。

1. **字幅**
   - 1:2（`PlejetJP`）：欧文を少し小さくして、半角2字の幅を全角1字にそろえます
   - 3:5（`PlejetJP35`）：欧文も和文も元の大きさのままで、欧文がゆったり表示されます
2. **合字**：`!=`や`=>`などを1つの記号として表示したくない場合や、アプリに合字の切り替えがない場合は、NL版を選びます
3. **アイコン**：Powerlineなどのプロンプトや、アイコンを表示するツールを使う場合は、NF版を選びます

| 合字 | アイコン | 1:2 | 3:5 | ダウンロードするzip |
|---|---|---|---|---|
| あり | なし | `PlejetJP` | `PlejetJP35` | `PlejetJP_v{版}.zip` |
| あり | あり | `PlejetJP NF` | `PlejetJP35 NF` | `PlejetJP_NF_v{版}.zip` |
| なし | なし | `PlejetJP NL` | `PlejetJP35 NL` | `PlejetJP_NL_v{版}.zip` |
| なし | あり | `PlejetJP NL NF` | `PlejetJP35 NL NF` | `PlejetJP_NL_NF_v{版}.zip` |

## 入手方法

[GitHub Releases](https://github.com/rinontech/plejet_jp/releases)から、使う版のzipをダウンロードして展開します。どのzipにも、1:2と3:5の両方が入っています。

## 動作環境

Windows 11、macOS、Linuxで使えます。

## インストール

- **Windows**：展開した`.ttf`ファイルをすべて選び、右クリックして「インストール」を選びます
- **macOS**：展開した`.ttf`ファイルをすべて選んで開き、Font Bookでインストールします
- **Linux**：`.ttf`ファイルを`~/.local/share/fonts/`に置き、`fc-cache -f`を実行します

インストールしたあとは、アプリを再起動してから、フォントの設定で名前を指定します。

## 設定例

### VS Code

`settings.json`に書きます。`true`を`false`にすると、合字を出しません。

```json
{
  "editor.fontFamily": "'PlejetJP', monospace",
  "editor.fontLigatures": true,
  "terminal.integrated.fontFamily": "'PlejetJP NF'",
  "terminal.integrated.fontLigatures.enabled": true
}
```

### JetBrains系IDE

設定の「エディター」→「フォント」で、フォントに`PlejetJP`などを選びます。合字は「合字を有効にする」で切り替えます。

### Windows Terminal

合字は、何も設定しなくても表示されます。出さない場合は、`settings.json`のプロファイル（すべてに適用するなら`profiles.defaults`）で、`calt`を`0`にします。

```json
"font": {
  "face": "PlejetJP NF",
  "features": { "calt": 0 }
}
```

### CSS

インストール済みのPCで表示する資料向けの例です。`calt`を`0`にすると、合字を出しません。

```css
code {
  font-family: "PlejetJP", monospace;
  font-feature-settings: "calt" 0;
}
```

JetBrains Monoの`zero`、`ss01`、`cv01`などの字形の切り替えも使えます。

## 注意事項

- `⇄`や`☀`など、全角にした記号の一部は、多くのターミナルが1マスとして扱うため、隣の文字と重なることがあります
- Linuxで等幅フォントだけを一覧に出すアプリでは、3:5（`PlejetJP35`）が一覧に出ないことがあります。その場合は、フォント名を直接指定するか、1:2を使ってください
- JetBrains系IDEのターミナルでは、合字を有効にしても表示されないことがあります（IntelliJ IDEA 2026.3.2では、JetBrains Monoでも同じです）
- Linuxでの表示は、実機では確かめていません（等幅の認識などを自動で検査しています）
- イタリックと、RegularとBold以外の太さはありません

## 非公式であること

PlejetJPは、JetBrains、IBM、Nerd Fontsの公式品ではなく、各社の承認を受けたものでもありません。

## ライセンス

- **フォント**：[SIL Open Font License 1.1](licenses/OFL.txt)。材料のライセンス原文は[licenses/materials/](licenses/materials/)に、NF版の記号の出所とライセンスは[licenses/symbols/SOURCES.md](licenses/symbols/SOURCES.md)にあります
- **ビルド用のコード**：[MIT License](LICENSE)

## 関連

- 更新履歴：[CHANGELOG.md](CHANGELOG.md)
- 開発に参加する：[CONTRIBUTING.md](CONTRIBUTING.md)
