"""Application tracker: <profile>/applications.csv (opens in Excel / Google Sheets)."""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from jobagent.paths import profile_path

COLUMNS = ["date", "line", "channel", "company", "role", "score", "resume_file", "status", "todo_for_you", "url"]
STATUS = ["not_applied", "to_apply", "resume_tailored", "form_filled", "awaiting_your_submit", "applied", "skip"]


def _default() -> Path:
    return profile_path("applications.csv")


def log(row: dict, path: str | Path | None = None) -> None:
    p = Path(path) if path else _default()
    p.parent.mkdir(parents=True, exist_ok=True)
    new = not p.exists()
    with open(p, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        if new:
            w.writeheader()
        w.writerow({"date": date.today().isoformat(), **{k: row.get(k, "") for k in COLUMNS if k != "date"}})


def _rows(path: str | Path | None):
    p = Path(path) if path else _default()
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def applied_today(path: str | Path | None = None, channel: str = "linkedin") -> int:
    today = date.today().isoformat()
    return sum(1 for r in _rows(path) if r["date"] == today and r["channel"] == channel)


def already_seen(company: str, role: str, path: str | Path | None = None) -> bool:
    return any(r["company"] == company and r["role"] == role for r in _rows(path))
