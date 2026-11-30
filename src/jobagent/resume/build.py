"""Apply an edit list to a master .docx while keeping its layout.

Only the text inside existing runs changes, so fonts, bold labels, tables, tab stops,
margins and photos stay exactly as in the master. An LLM writes the edit list; this
script does the editing (LLMs are bad at editing Word files directly).

edits.yaml:
  master: AlexChen_Master_EN.docx      # file name inside <profile>/masters/
  role: Finance Data Analyst Intern
  company: ExampleCo
  edits:
    - replace: {old: "<exact text from the master>", new: "<rewritten text>"}
    - delete_paragraph: "<text contained in the paragraph to delete>"
    - delete_paragraph_after: {anchor: "<text>", count: 1}
    - swap_paragraphs: {a: "<start of paragraph A>", b: "<start of paragraph B>"}

Usage:
  python -m jobagent.resume.build edits.yaml
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

import yaml
from docx import Document
from docx.text.paragraph import Paragraph

from jobagent.paths import load_preferences, profile_path

BAD_CHARS = r'[\\/:*?"<>|]'


def iter_paragraphs(doc):
    """Body paragraphs, paragraphs inside (nested) tables, headers and footers."""
    def from_container(c):
        for p in c.paragraphs:
            yield p
        for t in getattr(c, "tables", []):
            for row in t.rows:
                for cell in row.cells:
                    yield from from_container(cell)
    yield from from_container(doc)
    for s in doc.sections:
        for part in (s.header, s.footer):
            yield from from_container(part)


def replace_in_paragraph(p: Paragraph, old: str, new: str) -> bool:
    """Replace text even when it spans several runs.

    The new text inherits the formatting of the run where `old` starts;
    text and formatting before and after the match are untouched.
    """
    runs = p.runs
    full = "".join(r.text for r in runs)
    i = full.find(old)
    if i < 0:
        return False
    j = i + len(old)
    pos, first = 0, True
    for r in runs:
        start, end = pos, pos + len(r.text)
        pos = end
        if end <= i or start >= j:
            continue
        keep_before = r.text[: max(0, i - start)]
        keep_after = r.text[max(0, j - start):] if end > j else ""
        if first:
            r.text = keep_before + new + keep_after
            first = False
        else:
            r.text = keep_after
    return True


def delete_paragraph(p: Paragraph) -> None:
    el = p._element
    el.getparent().remove(el)


def _find(doc, text: str) -> list[Paragraph]:
    return [p for p in iter_paragraphs(doc) if text in p.text]


def apply_edits(master: str | Path, edits: list[dict], out: str | Path) -> list[str]:
    doc = Document(str(master))
    report: list[str] = []
    for e in edits:
        (op, arg), = e.items()
        if op == "replace":
            hits = [p for p in iter_paragraphs(doc) if replace_in_paragraph(p, arg["old"], arg["new"])]
            report.append(f"{'OK  ' if hits else 'MISS'} replace: {arg['old'][:40]!r}")
        elif op == "delete_paragraph":
            hits = _find(doc, arg)
            for p in hits:
                delete_paragraph(p)
            report.append(f"{'OK  ' if hits else 'MISS'} delete: {arg[:40]!r} ({len(hits)} paragraph(s))")
        elif op == "delete_paragraph_after":
            hits = _find(doc, arg["anchor"])
            n = 0
            if hits:
                nxt = hits[0]._element.getnext()
                for _ in range(arg.get("count", 1)):
                    if nxt is None:
                        break
                    after = nxt.getnext()
                    nxt.getparent().remove(nxt)
                    nxt, n = after, n + 1
            report.append(f"{'OK  ' if n else 'MISS'} delete {n} paragraph(s) after {arg['anchor'][:30]!r}")
        elif op == "swap_paragraphs":
            a, b = _find(doc, arg["a"]), _find(doc, arg["b"])
            if a and b:
                ea, eb = a[0]._element, b[0]._element
                tmp = copy.deepcopy(ea)
                ea.addprevious(copy.deepcopy(eb))
                eb.addprevious(tmp)
                ea.getparent().remove(ea)
                eb.getparent().remove(eb)
            report.append(f"{'OK  ' if a and b else 'MISS'} swap: {arg['a'][:25]!r} <-> {arg['b'][:25]!r}")
        else:
            report.append(f"MISS unknown operation: {op}")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    return report


def detect_lang(name: str) -> str:
    return "zh" if re.search(r"[一-鿿]", name) else "en"


def output_name(lang: str, role: str, company: str, prefix: str | None = None) -> str:
    """<prefix>_<role>_<company>.docx; prefix comes from preferences.yaml candidate.file_prefix."""
    if prefix is None:
        prefix = load_preferences().get("candidate", {}).get("file_prefix", {}).get(lang, "Resume")

    def clean(s: str) -> str:
        s = re.sub(BAD_CHARS, "", s).strip()
        return s if lang == "zh" else s.replace(" ", "")
    return f"{prefix}_{clean(role)}_{clean(company)}.docx"


def main(spec_path: str, masters_dir: str | None = None, out_dir: str | None = None) -> Path:
    spec = yaml.safe_load(Path(spec_path).read_text(encoding="utf-8"))
    masters = Path(masters_dir) if masters_dir else profile_path("masters")
    outd = Path(out_dir) if out_dir else profile_path("output")
    out = outd / output_name(detect_lang(spec["master"]), spec["role"], spec["company"])
    report = apply_edits(masters / spec["master"], spec.get("edits", []), out)
    for line in report:
        print(line)
    print("->", out)
    if any(line.startswith("MISS") for line in report):
        print("Some edits did not match. `old` must be copied character-for-character from the master.")
    return out


if __name__ == "__main__":
    main(*sys.argv[1:])
