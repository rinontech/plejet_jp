"""ヒントあり・なしの見比べ用フォントと、見本のHTMLを作る（公開しない）。

別の名前にするので、2つを同時にインストールして、エディタでも見比べられる。
"""

import html
import os
import sys
from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

from plejet_jp.build import build_file
from plejet_jp.materials import fetch
from plejet_jp.settings import Family, Weight, load_settings, load_version

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "build" / "hinting_trial"
BASE_FAMILY = "PlejetJP"
SIZES = (12, 13, 14, 15, 16)

SAMPLE = """\
// 全角スペース「　」と半角カナ ｱｲｳ、結合文字 あ\u3099 ん\u309a
const 合計 = items.filter((x) => x.price !== 0); // 税込み 1,980円
if (a <= b && c >= d) { return `${name}さん、こんにちは`; }
0O 1lI| {}[]() ｛｝［］（） → … ○●□■ ①※★ 鬱蒼とした薔薇
┌──────┬────────┐
│ 名前 │ 値     │
├──────┼────────┤
│ 東京 │ 13,960 │
└──────┴────────┘ ░▒▓█▀▄"""

STYLE = """\
:root { color-scheme: light dark; }
body { margin: 24px; font-family: system-ui, sans-serif; }
.pair { display: grid; grid-template-columns: repeat(2, max-content); gap: 8px 48px; }
pre { margin: 0; line-height: 1.32; }
.dark { background: #1e1e1e; color: #d4d4d4; padding: 16px; }
.light { background: #ffffff; color: #1f1f1f; padding: 16px; }
#zoom { font-weight: 700; }"""

SCRIPT = """\
const show = () => {
  const ratio = window.devicePixelRatio;
  document.getElementById("zoom").textContent =
    ratio === 1
      ? "等倍（100%）で表示しています。"
      : `今の倍率は${Math.round(ratio * 100)}%です。` +
        "Windowsの表示倍率とブラウザーのズームを、どちらも100%にしてください。";
};
show();
window.addEventListener("resize", show);"""


def main() -> int:
    settings = load_settings(ROOT / "config")
    version = load_version(ROOT / "pyproject.toml")
    materials = {m.id: fetch(m, ROOT / ".cache").files for m in settings.materials}
    base = next(family for family in settings.families if family.name == BASE_FAMILY)
    trials = {
        "ヒントあり": (_trial(base, "Hinted"), True),
        "ヒントなし": (_trial(base, "Unhinted"), False),
    }

    # 1プロセスが1ファイルを作る。CPUを使い切らないように、半分までにする
    workers = min(len(trials) * len(Weight), max(1, (os.cpu_count() or 2) // 2))
    with ProcessPoolExecutor(max_workers=workers) as executor:
        jobs = {
            (label, weight): executor.submit(
                build_file,
                family,
                weight,
                settings.characters,
                version,
                materials,
                OUTPUT,
                hinting=hinting,
            )
            for label, (family, hinting) in trials.items()
            for weight in Weight
        }
        paths = {key: job.result() for key, job in jobs.items()}

    for path in paths.values():
        print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1_000_000:.1f}MB")
    page = OUTPUT / "index.html"
    page.write_text(render_page(paths), encoding="utf-8", newline="\n")
    print(page.relative_to(ROOT))
    return 0


def _trial(base: Family, suffix: str) -> Family:
    return replace(
        base, name=f"{base.name} Trial {suffix}", file_stem=f"{base.file_stem}Trial{suffix}"
    )


def render_page(paths: Mapping[tuple[str, Weight], Path]) -> str:
    """pathsは、見出しと太さごとのフォントファイル。HTMLと同じフォルダーにあるものとする。"""
    labels = list(dict.fromkeys(label for label, _ in paths))
    faces = "\n".join(
        f'@font-face {{ font-family: "{label}"; src: url("{path.name}"); '
        f"font-weight: {700 if weight is Weight.BOLD else 400}; }}"
        for (label, weight), path in paths.items()
    )
    sections = []
    for theme in ("light", "dark"):
        for size in SIZES:
            cells = "".join(
                f'<pre class="{weight.value}" style="font: {size}px/1.32 \'{label}\'; '
                f'font-weight: {700 if weight is Weight.BOLD else 400}">{html.escape(SAMPLE)}</pre>'
                for weight in Weight
                for label in labels
            )
            heads = "".join(f"<strong>{size}px {label}</strong>" for label in labels)
            sections.append(
                f'<section class="{theme}"><div class="pair">{heads}{cells}</div></section>'
            )
    return (
        '<!DOCTYPE html>\n<html lang="ja">\n<meta charset="utf-8">\n'
        "<title>ヒント付けの見比べ</title>\n"
        f"<style>\n{faces}\n{STYLE}\n</style>\n"
        "<h1>ヒント付けの見比べ</h1>\n"
        '<p>左がヒントあり、右がヒントなし。上がRegular、下がBold。<span id="zoom"></span></p>\n'
        + "\n".join(sections)
        + f"\n<script>\n{SCRIPT}\n</script>\n</html>\n"
    )


if __name__ == "__main__":
    sys.exit(main())
