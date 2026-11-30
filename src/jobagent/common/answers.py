"""Answer book: look up a form field's answer in <profile>/answers.md and linkedin_answers.yaml.

answers.md is a set of Markdown tables `| field | answer |` (Chinese and/or English field names).
Special values:
  [SELF] / 【本人现填】 / [SENSITIVE] / 【敏感·现填】  -> never auto-filled; listed for you to fill
  [ASK]  / ASK / 【待补充】                         -> ask once, then save the answer
Unknown fields are reported as "unknown": ask once, then call remember() so it is never asked again.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

SELF_FILL = ("【本人现填】", "【敏感·现填】", "[SELF]", "[SENSITIVE]")
TO_ASK = ("【待补充】", "ASK", "[ASK]")

# form wording -> answer-book field
SYNONYMS = {
    "姓名": ["name", "full name", "真实姓名"],
    "手机号": ["手机", "联系电话", "mobile", "phone", "mobile phone number"],
    "邮箱": ["电子邮箱", "email", "e-mail", "email address"],
    "出生日期": ["生日", "出生年月", "date of birth"],
    "证件号码": ["身份证号", "身份证号码", "id number", "passport number"],
    "LinkedIn": ["linkedin profile", "个人主页", "website"],
    "意向城市": ["期望城市", "工作地点", "preferred location"],
    "最早到岗时间": ["到岗时间", "入职时间", "start date", "earliest start"],
    "期望薪资": ["期望年薪", "期望月薪", "expected salary"],
}


def _norm(s: str) -> str:
    return re.sub(r"[\s:：*＊()（）/、，,.\-_?？]+", "", s).lower()


@dataclass
class Lookup:
    status: str              # filled | self_fill | ask | unknown
    value: str = ""
    key: str = ""


@dataclass
class AnswerBook:
    entries: dict[str, str] = field(default_factory=dict)
    md_path: Path | None = None

    @classmethod
    def load(cls, md_path: str | Path | None = None, yaml_path: str | Path | None = None) -> "AnswerBook":
        book = cls()
        if md_path and Path(md_path).exists():
            book.md_path = Path(md_path)
            book._parse_md(book.md_path.read_text(encoding="utf-8"))
        if yaml_path and Path(yaml_path).exists():
            data = yaml.safe_load(Path(yaml_path).read_text(encoding="utf-8")) or {}
            for section in data.values():
                if isinstance(section, dict):
                    for k, v in section.items():
                        book.entries[str(k)] = str(v)
        return book

    def _parse_md(self, text: str) -> None:
        for line in text.splitlines():
            if not line.startswith("|") or set(line.replace("|", "").strip()) <= {"-", " ", ":"}:
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 2 and cells[0].lower() not in ("字段", "field", "附件", "attachment"):
                self.entries[cells[0]] = cells[1]
            elif len(cells) == 4 and re.match(r"\d{4}-\d{2}-\d{2}", cells[0]):   # "learned fields" log
                self.entries[cells[1]] = cells[2]

    def lookup(self, label: str) -> Lookup:
        n = _norm(label)
        if not n:
            return Lookup("unknown")
        key = next((k for k in self.entries if _norm(k) == n), None)          # 1) exact
        if key is None:                                                        # 2) synonyms
            for k, syns in SYNONYMS.items():
                if k in self.entries and any(_norm(s) == n or _norm(s) in n for s in syns):
                    key = k
                    break
        if key is None:                                                        # 3) containment
            hits = [k for k in self.entries if len(_norm(k)) >= 2 and (_norm(k) in n or n in _norm(k))]
            if hits:
                key = max(hits, key=lambda k: len(_norm(k)))
        if key is None:
            return Lookup("unknown")
        v = self.entries[key]
        if any(t in v for t in SELF_FILL):
            return Lookup("self_fill", key=key)
        if any(v.strip().startswith(t) for t in TO_ASK):
            return Lookup("ask", key=key)
        return Lookup("filled", value=v, key=key)

    def remember(self, label: str, answer: str, source: str) -> None:
        """Append a newly answered field to the end of answers.md (the "learned fields" table)."""
        self.entries[label] = answer
        if not self.md_path:
            return
        text = self.md_path.read_text(encoding="utf-8")
        row = f"| {date.today().isoformat()} | {label} | {answer} | {source} |"
        self.md_path.write_text(text.rstrip("\n") + "\n" + row + "\n", encoding="utf-8")
