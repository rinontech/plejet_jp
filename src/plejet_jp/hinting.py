"""ttfautohintによるヒント付けの後処理。"""

import io

from fontTools.ttLib import TTFont
from ttfautohint import TAError, ttfautohint


class HintingError(Exception):
    """ttfautohintが失敗した。"""


class AutoHinting:
    """完成したフォント全体にヒントを付ける。字形が変わる処理より後に置く。"""

    def apply(self, font: TTFont) -> TTFont:
        buffer = io.BytesIO()
        font.save(buffer)
        try:
            # no_info: 版の表記（name ID 5）に、ttfautohintの版を書き足さない
            hinted = ttfautohint(in_buffer=buffer.getvalue(), no_info=True)
        except TAError as error:
            raise HintingError(f"ヒントを付けられません: {error}") from error
        return TTFont(io.BytesIO(hinted))
