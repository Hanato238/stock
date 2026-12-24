"""マクロ更新前の data/macro/ を履歴として残す。

`macro.refresh` は data/macro/ のファイルを上書きするため、上書き前の状態を
`data/macro/history/<YYYY-MM-DD>/` にコピーしておく。日付は「保存対象の report.html が
生成された日」（ページ内の `ページ生成日時` → overall.json の `_meta.fetched_at` → 今日 の順）。
同じ日付のディレクトリが既にあれば上書きしない。実行ごとの記録は `history/log.jsonl` に追記する。
"""

from __future__ import annotations

import json
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from .store import _DEFAULT_DIR

# 履歴として保存する対象（indicator_catalog.json は静的設定なので対象外）
ARCHIVE_FILES = (
    "japan_market.json",
    "overall.json",
    "us.json",
    "sectors.json",
    "sectors_extra.json",
    "narrative.json",
    "report.html",
)

_GENERATED_RE = re.compile(r"ページ生成日時:\s*(\d{4}-\d{2}-\d{2})\s+\d{2}:\d{2}\s+UTC")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


class _StepLike(Protocol):
    name: str
    ok: bool
    detail: str


def _report_date(macro_dir: Path) -> str:
    """保存対象の生成日（YYYY-MM-DD）。取れなければ fetched_at、それも無ければ今日（UTC）。"""
    try:
        m = _GENERATED_RE.search((macro_dir / "report.html").read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    except OSError:
        pass
    try:
        meta = json.loads((macro_dir / "overall.json").read_text(encoding="utf-8")).get("_meta", {})
        m = _DATE_RE.match(str(meta.get("fetched_at", "")))
        if m:
            return m.group(0)
    except (OSError, ValueError, AttributeError):
        pass
    return datetime.now(UTC).strftime("%Y-%m-%d")


def archive_current(macro_dir: Path = _DEFAULT_DIR) -> Path | None:
    """現在の data/macro/ を history/<日付>/ にコピーする。

    report.html が無ければ何もせず None。同日のディレクトリが既にあればコピーせず
    その既存パスを返す（呼び出し側は戻り値のみでは区別不要）。
    """
    if not (macro_dir / "report.html").exists():
        return None
    dest = macro_dir / "history" / _report_date(macro_dir)
    if dest.exists():
        return dest
    dest.mkdir(parents=True)
    for name in ARCHIVE_FILES:
        src = macro_dir / name
        if src.exists():
            shutil.copy2(src, dest / name)
    return dest


def append_log(results: list[_StepLike], archived: Path | None, macro_dir: Path = _DEFAULT_DIR) -> None:
    """history/log.jsonl に 1 実行 1 行の JSON を追記する。"""
    entry = {
        "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "archived": archived.relative_to(macro_dir).as_posix() if archived else None,
        "steps": [{"name": r.name, "ok": r.ok, "detail": r.detail} for r in results],
    }
    log = macro_dir / "history" / "log.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
