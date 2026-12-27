from pathlib import Path

from hinting_trial import SIZES, render_page

from plejet_jp.settings import Weight


def test_page_shows_both_fonts_at_every_size() -> None:
    page = render_page(
        {
            (label, weight): Path(f"{stem}-{weight.value}.ttf")
            for label, stem in (("ヒントあり", "hinted"), ("ヒントなし", "unhinted"))
            for weight in Weight
        }
    )

    assert page.count("@font-face") == 4
    # 明るい背景と暗い背景で、大きさごとに、2種類のフォントを2つの太さで並べる
    assert page.count("<pre ") == 2 * len(SIZES) * 4
    assert 'url("unhinted-bold.ttf")' in page
    assert "x) =&gt; x.price" in page
