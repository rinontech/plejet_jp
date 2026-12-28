# NF版の記号の出所

PlejetJPのNF版（`PlejetJP NF`、`PlejetJP NL NF`、`PlejetJP35 NF`、`PlejetJP35 NL NF`）の記号は、Nerd Fonts 3.5.1の記号だけの版（`SymbolsNerdFontMono-Regular.ttf`、https://github.com/ryanoasis/nerd-fonts ）から採っています。Nerd Fonts自体のライセンス（MIT、Copyright (c) 2014 Ryan L McIntyre）は、`../materials/nerd_fonts_license.txt`にあります。

以下は、その記号の出所ごとの、名前、作者、ライセンス、URL、加えた変更です。ライセンス文は、このフォルダーにあります。

## すべての記号に加えた変更

Nerd Fontsが、まとめて行った変更：

- 各アイコン集の字形を、1つのフォントにまとめた
- 多くの字形を、元と違うコードポイントに割り当て直し、大きさと位置をそろえた

PlejetJPが、上の記号に加えた変更：

- 1emの単位を、2048から1000に変えた
- 送り幅を半角（1:2は540、3:5は600）にした
- アイコンは、縦横の比率を保ち、半角の1.5倍までの幅に収まる大きさに縮め、位置を調整した。U+EE00〜EE0B（プログレスバーとスピナー）は、半角の幅に収めた
- U+E0B0〜E0D7（Powerline系）は、半角の幅と行の高さいっぱいに、比率を変えて伸ばした
- 太さがBoldのフォントにも、同じ字形を使った
- ヒント（ttfautohint）を付けた

## Codicons

- 作者：Microsoft Corporation
- ライセンス：CC BY 4.0（https://creativecommons.org/licenses/by/4.0/ ）
- URL：https://github.com/microsoft/vscode-codicons
- 版：0.0.45
- ライセンス文：[codicons.txt](codicons.txt)、[cc_by_4.0.txt](cc_by_4.0.txt)、[cc_by_3.0.txt](cc_by_3.0.txt)
- Nerd Fontsが加えた変更：元のフォントで壊れていたU+EA91とU+EBF0の字形を直した
- 補足：含まれるGitのロゴは、Jason Long（https://bsky.app/profile/jasonlong.me ）の作品で、CC BY 3.0（https://creativecommons.org/licenses/by/3.0/ ）

## Devicons

- 作者：konpaと、Deviconの貢献者
- ライセンス：MIT
- URL：https://github.com/devicons/devicon
- 版：2.17.0
- ライセンス文：[devicon.txt](devicon.txt)
- Nerd Fontsが加えた変更：単色の版（plain）を優先して選び、独自のアイコンフォントにまとめた。取り込みに問題があった字形や複雑すぎる字形は、手直しした

## Devicons（分岐前の版）

- 作者：Theodore Vorillas（vorillaz）
- ライセンス：MIT
- URL：https://github.com/vorillaz/devicons
- 版：1.8.1（Nerd Fontsの呼び方。公式の1.8.1はなく、既定のブランチから取られたもの）
- ライセンス文：[devicons_vorillaz.txt](devicons_vorillaz.txt)
- Nerd Fontsが加えた変更：Deviconに引き継がれなかった少数の字形を、Deviconの字形と同じフォントにまとめた

## Hack（太い括弧）

- 作者：Source Foundry Authors
- ライセンス：MIT（もとのBitstream Vera Sans Monoに由来する部分は、Bitstream Vera License）
- URL：https://github.com/source-foundry/Hack
- 版：3.003
- ライセンス文：[extraglyphs_hack.txt](extraglyphs_hack.txt)
- Nerd Fontsが加えた変更：U+276C〜2771（太い括弧）の字形を取り出した

## Fira Code（プログレスバーとスピナー）

- 作者：The Fira Code Project Authors
- ライセンス：SIL Open Font License 1.1
- URL：https://github.com/tonsky/FiraCode
- 版：Nerd Fontsは版を示していない。ライセンス文は、取り込まれた時点（2024年11月）で最新の6.2のもの
- ライセンス文：[fira_code.txt](fira_code.txt)
- Nerd Fontsが加えた変更：U+EE00〜EE0Bの字形を取り出し、字形の左右のはみ出しを除いた
- 補足：Nerd Fontsの出所の表には載っていないが、Nerd Fontsの変更履歴に、Fira Codeから採ったと書かれている

## Font Awesome

- 作者：Fonticons, Inc.
- ライセンス：CC BY 4.0（https://creativecommons.org/licenses/by/4.0/ ）
- URL：https://github.com/FortAwesome/Font-Awesome
- 版：6.5.1（音量のアイコンは7.3.1）
- ライセンス文：[font_awesome.txt](font_awesome.txt)、[cc_by_4.0.txt](cc_by_4.0.txt)
- Nerd Fontsが加えた変更：公開されているSVGから一部のアイコンを選んで、独自のフォントを作り、7.3.1の音量のアイコンを加えた

## Font Awesome Extension

- 作者：André Luiz Gava
- ライセンス：MIT
- URL：https://github.com/AndreLZGava/font-awesome-extension
- 版：0.0.3
- ライセンス文：[font_awesome_extension.txt](font_awesome_extension.txt)
- Nerd Fontsが加えた変更：コードポイントの割り当て直し

## Font Logos

- 作者：Lukas Wと、貢献者
- ライセンス：Unlicense（パブリックドメイン）
- URL：https://github.com/lukas-w/font-logos
- 版：1.4.0（字形フォントの表記。Nerd Fontsの表には1.3.0とある）
- ライセンス文：[font_logos.txt](font_logos.txt)
- Nerd Fontsが加えた変更：なし（割り当てと大きさの調整を除く）

## Material Design Icons

- 作者：Pictogrammers
- ライセンス：Apache License 2.0
- URL：https://github.com/Templarian/MaterialDesign-Font
- 版：2022年10月6日に取得されたもの
- ライセンス文：[material_design_icons.txt](material_design_icons.txt)、[apache_2.0.txt](apache_2.0.txt)
- Nerd Fontsが加えた変更：元のフォントで壊れていたU+F1522の字形を直した

## Octicons

- 作者：GitHub Inc.
- ライセンス：MIT
- URL：https://github.com/primer/octicons
- 版：18.3.0
- ライセンス文：[octicons.txt](octicons.txt)
- Nerd Fontsが加えた変更：アイコンフォントに作り直し、コードポイントを割り当てた

## Seti UIと、Nerd Fontsの独自の字形

- 作者：Jesse Weed（Seti UI）、Ryan L McIntyre（Nerd Fontsの独自の字形）
- ライセンス：MIT
- URL：https://github.com/jesseweed/seti-ui
- 版：0.8.1
- ライセンス文：[seti_ui.txt](seti_ui.txt)、`../materials/nerd_fonts_license.txt`
- Nerd Fontsが加えた変更：Seti UIのアイコンを改変し、独自の字形と合わせて1つのフォントにした

## Pomicons

- 作者：Gabriele Lana（字形フォントの著作権表示は、Davide Bignotti）
- ライセンス：SIL Open Font License 1.1（予約フォント名：Pomicons）
- URL：https://github.com/gabrielelana/pomicons
- 版：1.001
- ライセンス文：[pomicons.txt](pomicons.txt)
- Nerd Fontsが加えた変更：なし（割り当てと大きさの調整を除く）

## Powerline Extra Symbols

- 作者：Ryan L McIntyre
- ライセンス：MIT
- URL：https://github.com/ryanoasis/powerline-extra-symbols
- 版：1.200
- ライセンス文：[powerline_extra.txt](powerline_extra.txt)
- Nerd Fontsが加えた変更：字形を追加し（U+E0CA、U+2630、U+E0D6、U+E0D7）、一部の字形の形を調整した

## Powerline Symbols

- 作者：Kim Silkebækkenと、貢献者
- ライセンス：MIT
- URL：https://github.com/powerline/powerline
- 版：1.000（2013年ごろ）
- ライセンス文：[powerline_symbols.txt](powerline_symbols.txt)
- Nerd Fontsが加えた変更：U+E0B0とU+E0B2の直線の側を、7%延ばした

## IEC Power Symbols

- 作者：Joe Loughry
- ライセンス：MIT
- URL：https://github.com/jloughry/Unicode
- 版：2015年2月のもの
- ライセンス文：[iec_power_symbols.txt](iec_power_symbols.txt)
- Nerd Fontsが加えた変更：なし（割り当てと大きさの調整を除く）

## Weather Icons

- 作者：Erik Flowers、Lukas Bischoff（第1版の絵）
- ライセンス：SIL Open Font License 1.1
- URL：https://github.com/erikflowers/weather-icons
- 版：2.0.10（字形フォントは1.100）
- ライセンス文：[weather_icons.txt](weather_icons.txt)
- Nerd Fontsが加えた変更：コードポイントの割り当て直し
- 補足：配布元にはライセンス文のファイルがなく、READMEに「Weather Icons licensed under SIL OFL 1.1」と書かれている。ライセンス文は、Nerd Fontsが同梱しているもの（著作権者の欄はひな形のまま）
