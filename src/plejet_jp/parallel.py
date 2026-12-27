"""ファイルごとの処理を、別プロセスで並列に行う。"""

import os
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from itertools import starmap
from typing import Any


def default_jobs() -> int:
    """CPUとメモリを使い切らないように、論理CPUの半分にする（ビルド1件のメモリは約0.5GB）。"""
    return max(1, (os.process_cpu_count() or 2) // 2)


def in_parallel[T](
    function: Callable[..., T], arguments: Sequence[tuple[Any, ...]], jobs: int
) -> Iterator[T]:
    """functionをargumentsの組ごとに呼び、結果を渡した順に返す。

    functionはモジュールの直下の関数にする。1件か1並列なら、このプロセスで呼ぶ。
    失敗したら、まだ始めていない分は取りやめて、例外を伝える。
    """
    workers = min(jobs, len(arguments))
    if workers <= 1:
        yield from starmap(function, arguments)
        return
    with ProcessPoolExecutor(max_workers=workers) as executor:
        yield from executor.map(function, *zip(*arguments, strict=True))
