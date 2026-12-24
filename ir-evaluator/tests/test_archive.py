"""マクロ履歴保存（macro/archive.py）のテスト。tmp_path のみ使用し外部APIは呼ばない。"""

import json

from macro import archive
from macro.refresh import StepResult


def _make(tmp_path, generated="2026-12-14 22:00", fetched_at=None):
    (tmp_path / "report.html").write_text(
        f"<p>ページ生成日時: {generated} UTC ／ データ最終更新: x</p>", encoding="utf-8"
    )
    (tmp_path / "us.json").write_text("{}", encoding="utf-8")
    (tmp_path / "indicator_catalog.json").write_text("{}", encoding="utf-8")
    if fetched_at:
        (tmp_path / "overall.json").write_text(
            json.dumps({"_meta": {"fetched_at": fetched_at}}), encoding="utf-8"
        )


def test_returns_none_without_report(tmp_path):
    assert archive.archive_current(tmp_path) is None
    assert not (tmp_path / "history").exists()


def test_archives_with_generated_date_and_skips_catalog(tmp_path):
    _make(tmp_path, fetched_at="2020-01-01T00:00:00+00:00")
    dest = archive.archive_current(tmp_path)
    assert dest == tmp_path / "history" / "2026-12-14"
    assert (dest / "report.html").exists()
    assert (dest / "us.json").exists()
    assert not (dest / "indicator_catalog.json").exists()


def test_date_falls_back_to_fetched_at(tmp_path):
    _make(tmp_path, generated="不明", fetched_at="2025-05-06T01:02:03+00:00")
    assert archive.archive_current(tmp_path).name == "2025-05-06"


def test_date_falls_back_to_today(tmp_path):
    _make(tmp_path, generated="不明")
    today = archive.datetime.now(archive.UTC).strftime("%Y-%m-%d")
    assert archive.archive_current(tmp_path).name == today


def test_existing_dir_is_not_overwritten(tmp_path):
    _make(tmp_path)
    dest = tmp_path / "history" / "2026-12-14"
    dest.mkdir(parents=True)
    (dest / "us.json").write_text("old", encoding="utf-8")
    assert archive.archive_current(tmp_path) == dest
    assert (dest / "us.json").read_text(encoding="utf-8") == "old"
    assert not (dest / "report.html").exists()


def test_append_log_appends_one_line_per_run(tmp_path):
    results = [StepResult("archive", True, "ok"), StepResult("us", False, "失敗")]
    archive.append_log(results, tmp_path / "history" / "2026-12-14", tmp_path)
    archive.append_log(results, None, tmp_path)
    lines = (tmp_path / "history" / "log.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    first, second = (json.loads(x) for x in lines)
    assert first["archived"] == "history/2026-12-14"
    assert second["archived"] is None
    assert first["steps"][1] == {"name": "us", "ok": False, "detail": "失敗"}
    assert "失敗" in lines[0]  # ensure_ascii=False
