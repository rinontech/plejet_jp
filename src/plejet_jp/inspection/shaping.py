"""合字と異体字の検査。実際に文字を組み、字形の名前で確かめる。"""

from collections.abc import Iterator

from plejet_jp.inspection.subject import Subject
from plejet_jp.settings import Ligatures

LIGATURES = ("!==", "=>", "->")


def check_ligatures(subject: Subject) -> Iterator[str]:
    """合字のあるファミリーは、既定で置き換わり、caltを無効にすると元に戻る。

    合字のないファミリーは、caltやdligを有効にしても置き換わらない。
    """
    expects_ligatures = subject.family.ligatures is Ligatures.CONTEXTUAL
    for text in LIGATURES:
        plain = tuple(subject.characters.get(ord(character)) for character in text)
        if expects_ligatures:
            if subject.shape(text).glyph_names == plain:
                yield f"{text}が、既定で合字になりません"
            if subject.shape(text, calt=False).glyph_names != plain:
                yield f"{text}が、caltを無効にしても合字になります"
        else:
            if subject.shape(text).glyph_names != plain:
                yield f"{text}が、既定で合字になります"
            if subject.shape(text, calt=True, dlig=True).glyph_names != plain:
                yield f"{text}が、caltかdligで合字になります"


def check_slashed_zero(subject: Subject) -> Iterator[str]:
    if subject.shape("0", zero=True).glyph_names == subject.shape("0").glyph_names:
        yield "zeroを指定しても、0の字形が変わりません"
