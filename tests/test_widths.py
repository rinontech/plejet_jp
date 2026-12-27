from pathlib import Path

import pytest

from plejet_jp.settings import load_character_rules
from plejet_jp.widths import WidthClass, japanese_width, latin_width

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
HALF_WIDTH = load_character_rules(CONFIG_DIR / "characters.toml").half_width


def test_latin_width_follows_the_advance() -> None:
    assert latin_width(0) is WidthClass.ZERO
    assert latin_width(600) is WidthClass.HALF


@pytest.mark.parametrize(
    ("characters", "expected"),
    [
        ("\u3099\u309a\u0305\u20dd", WidthClass.ZERO),
        ("ɐϐḾﬁʰÅ", WidthClass.HALF),
        ("ｱﾞ｡\uffe8", WidthClass.HALF),
        ("\u02c8\u02de\u2011\u2012\u2002", WidthClass.HALF),
        ("あ漢①※★―ⅠⅰＡａ｛｝゛\u2003\u3000", WidthClass.FULL),
        ("\U00020b9f", WidthClass.FULL),
    ],
)
def test_japanese_width(characters: str, expected: WidthClass) -> None:
    assert {japanese_width(ord(c), HALF_WIDTH) for c in characters} == {expected}
