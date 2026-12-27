"""合字と異体字の検査。実際に文字を組み、字形の名前で確かめる。"""

from collections.abc import Iterator

from plejet_jp.inspection.subject import Subject
from plejet_jp.settings import Ligatures

LIGATURES = ("!==", "=>", "->")


def check_ligatures(subject: Subject) -> Iterator[str]:
    """既定とcaltでは置き換わらない。dligでは、合字のあるファミリーだけで置き換わる。"""
    expects_ligatures = subject.family.ligatures is Ligatures.DISCRETIONARY
    for text in LIGATURES:
        plain = tuple(subject.characters.get(ord(character)) for character in text)
        if subject.shape(text).glyph_names != plain:
            yield f"{text}が、既定で合字になります"
        if subject.shape(text, calt=True).glyph_names != plain:
            yield f"{text}が、caltで合字になります"
        if (subject.shape(text, dlig=True).glyph_names != plain) != expects_ligatures:
            yield f"{text}が、dligで合字に{'なりません' if expects_ligatures else 'なります'}"


def check_slashed_zero(subject: Subject) -> Iterator[str]:
    if subject.shape("0", zero=True).glyph_names == subject.shape("0").glyph_names:
        yield "zeroを指定しても、0の字形が変わりません"
