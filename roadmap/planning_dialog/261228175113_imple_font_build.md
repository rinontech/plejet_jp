# PlejetJP 実装計画（imple）

- 対象のプランアセット：[plejet_jp_SPEC_v4.md](../specs/plejet_jp_SPEC_v4.md)
- 要件の正本はスペックシート。この文書は、それを「どう作るか」だけを定める

## 1. 方針

- 「何を作るか」はTOMLの設定、「どう作るか」はPythonの処理に分ける。種類や材料の追加は、設定と、必要なら供給元クラスの追加だけで済ませる
- 合成の処理は、種類の名前や「NF」「35」「NL」を知らない。違いは、供給元の並び、字幅の値、後処理の並びとして、組み立て役（`recipe.py`）が渡す
- 完成品の検査は、フォントファイルだけを読む。合成のコードを呼ばない（同じ誤りを、作る側と調べる側で共有しないため）
- 設定の誤り、SHA-256の不一致、供給元にない文字の要求は、その場で例外にして止める。黙って飛ばさない

## 2. 構成

```
plejet_jp/
├─ pyproject.toml / uv.lock / .python-version
├─ config/
│  ├─ materials.toml      材料の版、URL、SHA-256、取り出すファイル
│  ├─ families.toml       8ファミリーの定義
│  └─ characters.toml     字幅と字形の例外（｛｝、欧文に付く17字、縦を縮めない範囲）
├─ src/plejet_jp/
│  ├─ settings.py         設定の読み込みと型
│  ├─ materials.py        取得、照合、キャッシュ、取り出し
│  ├─ widths.py           字幅の判定
│  ├─ glyph_sources/      base（約束）、latin、japanese、symbols、visible_space
│  ├─ composer.py         合成
│  ├─ features.py         合字の除去
│  ├─ naming.py           名前、著作権表示、版
│  ├─ metrics.py          行の高さ、等幅の印、文字コードの範囲
│  ├─ hinting.py          ttfautohintの呼び出し
│  ├─ recipe.py           ファミリーの定義から部品を組み立てる
│  ├─ build.py            1ファイルのビルドと、並列実行
│  ├─ inspection/         完成したフォントとzipの検査
│  ├─ packaging.py        zipの作成
│  └─ cli.py
├─ licenses/              材料と記号のライセンス原文、出所の一覧
├─ scripts/check.py       checkコマンド
├─ tests/
├─ .cache/                材料（Gitの対象外）
└─ build/                 フォントとzip（Gitの対象外）
```

## 3. コンポーネントの責務

| 部品 | すること | 知らないこと |
|---|---|---|
| `settings` | TOMLを読み、型付きの値にする。欠けや重複を検出する | フォントの中身 |
| `materials` | 取得、SHA-256の照合、必要なファイルだけの取り出し | ファミリーの違い |
| `widths` | 文字ごとに`ZERO`・`HALF`・`FULL`を返す | 字形、実際の数値（540など） |
| `glyph_sources` | 収録文字の一覧と、セルに収めた字形を返す | ほかの供給元、優先順位 |
| `composer` | 供給元を順に重ね、土台のフォントに字形を加える | どの供給元が何か |
| `features` | OpenTypeの機能表だけを変える | 字形、ファミリー名 |
| `naming`・`metrics` | 名前と寸法の表を書く | 字形 |
| `hinting` | 完成したフォントにヒントを付ける | 合成の手順 |
| `inspection` | 完成品を読み、公開の条件を確かめる | 作り方 |
| `packaging` | フォントとライセンス文をzipにする | 作り方 |

## 4. インターフェース

型の概形。細部は実装時に決めてよい。

```python
class WidthClass(Enum):
    ZERO = 0
    HALF = 1
    FULL = 2

@dataclass(frozen=True)
class CellMetrics:
    half: int          # 540 または 600
    full: int          # 1080 または 1000
    ascent: int        # 1020
    descent: int       # -300

@dataclass(frozen=True)
class PlacedGlyph:
    outline: Glyph     # 1em = 1000。セルの左端が x = 0
    advance: int       # 0、half、full のどれか

class GlyphSource(Protocol):
    def codepoints(self) -> frozenset[int]: ...
    def glyph(self, codepoint: int) -> PlacedGlyph: ...

def compose(base: TTFont, sources: Sequence[GlyphSource]) -> TTFont: ...

class FontStep(Protocol):                 # features、naming、metrics、hinting が従う
    def apply(self, font: TTFont) -> TTFont: ...
```

### ファミリーの定義（`families.toml`の1件）

```toml
[[family]]
name = "PlejetJP NF"
file_stem = "PlejetJPNF"
half = 540
full = 1080
latin_scale = 0.9
symbols = true
ligatures = "contextual"   # または "none"
package = "PlejetJP_NF"
```

`symbols`と`ligatures`を見て分岐するのは`recipe.py`だけとし、結果を供給元と後処理の並びに変える。

## 5. 供給元と優先順位

`compose`には、上にあるものが勝つ順で渡す。

1. `VisibleSpaceSource`：U+3000
2. `SymbolSource`（私用領域。NF版だけ）
3. `LatinSource`：JetBrains Mono。`characters.toml`の除外（U+FF5B、U+FF5D）を収録文字から外す
4. `JapaneseSource`：IBM Plex Sans JP
5. `SymbolSource`（私用領域以外の14字。NF版だけ）

### 土台

- 土台はJetBrains Mono。コードポイントを持たない字形（合字、`ss01`などの異体字）、GSUB、GPOS、GDEFを引き継ぐため
- 元のヒント（`fpgm`・`prep`・`cvt `と字形の命令）は、拡大縮小と合わなくなるので、最初に取り除く
- 1:2では、字形、送り幅、GPOSの位置をまとめて0.9倍にする。例外の範囲（U+2580〜259F、U+E0B0〜E0B3）は、横だけ0.9倍にする
- 上位の供給元に置き換えられて参照されなくなった字形は、合成のあとに取り除く

### 字幅の判定（`widths.py`）

上から順に当てはめる。JetBrains Monoの字は、元が幅0なら`ZERO`、それ以外は`HALF`。Plexの字は次による。

1. 結合文字（一般カテゴリがMn・Me）：`ZERO`
2. `characters.toml`に挙げた17字：`HALF`
3. 半角カナと半角形（U+FF61〜FFDC、U+FFE8〜FFEE）：`HALF`
4. 用字がラテン、ギリシャ、キリルで、一般カテゴリが文字（L*）のもの。全角形（U+FF01〜FF60）は除く：`HALF`
5. それ以外：`FULL`。ローマ数字（`Ⅰ`、`ⅰ`など）は数字（Nl）なので、ここに入る

### 文字ごとの流れの例（`PlejetJP`、1:2）

| 文字 | 流れ | 結果 |
|---|---|---|
| `a` | LatinSourceにある → 0.9倍 | 540 |
| `あ` | JapaneseSourceだけにある → 大きさは変えず、1080の中央 | 1080 |
| `→` | 両方にある → LatinSourceが勝つ | 540 |
| `｛` | LatinSourceから除外 → JapaneseSource | 1080 |
| `ɐ` | JapaneseSourceだけにある → 幅540に収まるまで縮め、中央 | 540 |
| U+3099 | 結合文字 → 直前の全角の字に重なる位置（xが負）に置く | 0 |
| U+0305 | 結合文字 → 直前の半角の字に重なる位置（xが負）に置く | 0 |
| U+0361 | 2字をつなぐ結合文字 → 直前の字と次の字の境目（x = 0）を中心に置く | 0 |
| `█` | LatinSource。例外の範囲 → 横だけ0.9倍 | 540、高さ1320 |
| U+3000 | VisibleSpaceSource | 1080 |

- 結合文字のうち、U+3099・U+309A・U+20DD・U+20DEは全角の字に、U+0361は前後の2字に、残りの22字は半角の字に重ねる。27字ともGDEFで結合文字（Mark）に分類する

### 記号（Nerd Fonts）

- 1emを2048から1000へそろえてから置く
- U+E0B0〜E0D7：半角の幅×行の高さ（1320）に伸ばす。隣とつながるように、わずかに重ねる
- それ以外：比率を保ち、幅は半角の1.5倍まで、高さは行の高さまでに収める
- 記号のフォントは1つだけなので、Boldにも同じものを使う

## 6. 後処理

次の順で適用する。

1. **合字**：`contextual`は、機能表を変えず、`calt`に残す。`none`は`calt`を取り除く（各言語の参照番号も直す）。`calt`の処理はほかの機能と共有されていないことを確認済み（154個すべて専用）
2. **不要な字形と処理の除去**
3. **名前と版**：ID 1・2・3・4・5・6・0・13・14と、`head.fontRevision`、`macStyle`、`fsSelection`、`usWeightClass`。版の正本は`pyproject.toml`
4. **寸法**：hhea、typo、winとも1020・300、行間0。等幅の印（`post.isFixedPitch`、PANOSE、`xAvgCharWidth`は半角の幅）と、日本語を含む文字コードの範囲
5. **ヒント付け**：すべてのファミリーで、最後に必ず行う。有無を選ぶ手段は設けない（ヒントなしのフォントを誤って配らないため）

## 7. 再現性

- `head.created`・`head.modified`は固定値にし、保存時の自動更新を止める
- zipは、ファイルの並び、日時、属性を固定する
- 同じ種類を2回ビルドして、SHA-256が一致することを検査する

## 8. コマンド

| コマンド | 内容 |
|---|---|
| `uv run plejet fetch` | 材料の取得と照合 |
| `uv run plejet build [--family 名前] [--weight 太さ] [--jobs 数]` | 合成。省くと全16ファイル。ファイルごとに別プロセスで並列に行う |
| `uv run plejet inspect` | 完成したフォントとzipの検査。ファイルごとに並列に行う |
| `uv run plejet package` | zip4つの作成 |
| `uv run plejet all` | 上の4つを順に実行 |
| `uv run python scripts/check.py` | checkコマンド。Ruff（lint・書式）、mypy（型）、pytestを並列に行い、失敗した部分だけを表示する |

- `build`の並列数の既定は、CPUとメモリを使い切らない値にする
- 型検査はスペックシートの技術スタックにないため、開発用の依存としてmypyを加える

## 9. 検査の対応

| 公開の条件（スペックシート7） | 置き場所 | 方法 |
|---|---|---|
| 字幅が3種類だけ、幅の比、半角の記号、`｛｝`、結合文字 | `inspection/widths.py` | 表の値と、uharfbuzzで組んだ幅 |
| ブロック要素の高さ | `inspection/widths.py` | 字形の上端と下端 |
| 収録文字の欠け、NFの混入 | `inspection/coverage.py` | 材料の文字一覧との差、字形の比較 |
| 合字の既定と`calt`の無効化、NL、`zero` | `inspection/shaping.py` | uharfbuzzで組んだ字形の名前 |
| 名前、著作権表示、8ファミリーの重複、RegularとBoldの組 | `inspection/names.py` | name、OS/2、head |
| zipのライセンス文 | `inspection/packages.py` | zipの中身の一覧 |
| Linuxでの認識（1:2だけ） | `scripts/check_fontconfig.py`（CI） | `fc-scan`で字幅の種類を読む。1:2は等幅系（`spacing`が90以上）を必須とし、3:5は値を表示するだけ |

- 単体テストは、テストの中で作る小さなフォントを使い、材料がなくても動くようにする

## 10. ライセンス文

- `licenses/`に、材料3つの原文、記号の出所ごとの原文、出所の一覧（名前、作者、ライセンス、URL、加えた変更）を置く。`packaging`は、ファミリーの定義に応じて必要なものを選ぶ
- 記号の出所は、Nerd Fonts 3.5.1の`license-audit.md`にある13件を出発点に、配布元の原文で確かめる
- リポジトリ直下の`LICENSE`はビルド用のコードのMIT。フォントのOFL 1.1は`licenses/`に置き、READMEで両者の範囲を説明する

## 11. 未決定項目の扱い

- なし。ヒント付けは、W2-6でユーザーが「あり」に決め、T3-1で仕様変更として記録した
