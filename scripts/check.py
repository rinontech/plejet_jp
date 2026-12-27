"""checkコマンド。lint・書式・型・テストを並列に実行し、失敗した部分だけを表示する。"""

import io
import os
import subprocess
import sys
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHECKS: Mapping[str, Sequence[str]] = {
    "ruff check": (sys.executable, "-m", "ruff", "check", "--output-format=concise", "."),
    "ruff format": (sys.executable, "-m", "ruff", "format", "--check", "."),
    "mypy": (sys.executable, "-m", "mypy"),
    "pytest": (sys.executable, "-m", "pytest", "-q", "--tb=short"),
}


@dataclass(frozen=True)
class Result:
    name: str
    returncode: int
    output: str


def run_check(name: str, command: Sequence[str]) -> Result:
    completed = subprocess.run(
        command,
        cwd=ROOT,
        env={**os.environ, "PYTHONUTF8": "1"},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return Result(name, completed.returncode, completed.stdout.strip())


def run_all(checks: Mapping[str, Sequence[str]]) -> list[Result]:
    with ThreadPoolExecutor(max_workers=len(checks)) as executor:
        return list(executor.map(run_check, checks.keys(), checks.values()))


def report(results: Sequence[Result]) -> str:
    failed = [result for result in results if result.returncode != 0]
    if not failed:
        return "check: OK（" + "、".join(result.name for result in results) + "）"
    sections = [f"--- {r.name}（終了コード {r.returncode}）---\n{r.output}" for r in failed]
    summary = "check: 失敗（" + "、".join(result.name for result in failed) + "）"
    return "\n\n".join([*sections, summary])


def main() -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors="replace")
    results = run_all(CHECKS)
    print(report(results))
    return int(any(result.returncode != 0 for result in results))


if __name__ == "__main__":
    sys.exit(main())
