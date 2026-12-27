import sys

from check import report, run_all


def test_report_shows_only_failed_checks() -> None:
    results = run_all(
        {
            "passing": (sys.executable, "-c", "print('quiet')"),
            "failing": (sys.executable, "-c", "print('詳細'); raise SystemExit(3)"),
        }
    )
    text = report(results)

    assert [result.returncode for result in results] == [0, 3]
    assert "詳細" in text
    assert "quiet" not in text
    assert "failing（終了コード 3）" in text


def test_report_is_one_line_when_all_pass() -> None:
    results = run_all({"passing": (sys.executable, "-c", "print('quiet')")})

    assert report(results) == "check: OK（passing）"
