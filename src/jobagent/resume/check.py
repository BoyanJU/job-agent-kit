"""Pre-delivery checks for a tailored resume.

  python -m jobagent.resume.check <profile>/output/<file>.docx --master <profile>/masters/<master>.docx

Checks:
  - file name follows <prefix>_<role>_<company>.docx
  - no banned terms (preferences.yaml resume_rules.banned_terms)
  - page count: not longer than the master (or max_pages when no master is given).
    Comparing with the master avoids false alarms when fonts such as Calibri are
    missing and LibreOffice substitutes wider ones.
  - no font/size/bold combination that the master does not already use
"""
from __future__ import annotations

import argparse
import re
import tempfile
from collections import Counter
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from jobagent.paths import load_preferences
from jobagent.resume.build import detect_lang, iter_paragraphs
from jobagent.upload.uploader import docx_to_pdf


def style_fingerprint(path: str | Path) -> Counter:
    doc = Document(str(path))
    fp = Counter()
    for p in iter_paragraphs(doc):
        for r in p.runs:
            if r.text.strip():
                fp[(r.font.name, r.font.size.pt if r.font.size else None, bool(r.bold))] += 1
    return fp


def _pages(docx: Path) -> int:
    return len(PdfReader(str(docx_to_pdf(docx, Path(tempfile.mkdtemp())))).pages)


def check(docx: str | Path, master: str | Path | None = None) -> list[str]:
    prefs = load_preferences()
    rules = prefs.get("resume_rules", {})
    p = Path(docx)
    issues: list[str] = []
    lang = detect_lang(p.name)
    if not re.match(r"^[^_]+_[^_]+_[^_]+\.docx$", p.name):
        issues.append(f"file name should be <prefix>_<role>_<company>.docx: {p.name}")
    text = "\n".join(par.text for par in iter_paragraphs(Document(str(p))))
    for term in rules.get("banned_terms", []):
        if term.lower() in text.lower():
            issues.append(f"banned term found: {term}")
    try:
        pages = _pages(p)
        limit = _pages(Path(master)) if master else rules.get("max_pages", {}).get(lang, 2)
        if pages > limit:
            issues.append(f"{pages} pages, longer than {'the master' if master else 'the limit'} ({limit})")
    except RuntimeError as e:
        issues.append(f"page count skipped: {e}")
    if master:
        new = set(style_fingerprint(p)) - set(style_fingerprint(master))
        if new:
            issues.append(f"font/size/bold combinations not in the master: {sorted(map(str, new))}")
    return issues


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("--master")
    a = ap.parse_args()
    res = check(a.docx, a.master)
    print("PASS" if not res else "\n".join("FAIL " + i for i in res))
