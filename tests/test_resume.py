from pathlib import Path

import yaml
from docx import Document
from docx.shared import Pt

from jobagent.paths import ROOT
from jobagent.resume import check as check_mod
from jobagent.resume.build import apply_edits, iter_paragraphs, main, output_name
from jobagent.resume.check import check, style_fingerprint


def make_master(path: Path) -> Path:
    """Master-like doc: table cell with 'bold label: plain text' runs."""
    d = Document()
    cell = d.add_table(rows=1, cols=1).cell(0, 0)
    for head, body in [("Pipeline Analysis: ", "Tracked 80+ sales opportunities."),
                       ("Cost Reporting: ", "Built a weekly Excel report."),
                       ("Misc: ", "Prepared slides.")]:
        p = cell.add_paragraph()
        r1 = p.add_run(head); r1.bold = True; r1.font.size = Pt(10.5); r1.font.name = "Calibri"
        r2 = p.add_run(body); r2.font.size = Pt(10.5); r2.font.name = "Calibri"
    d.save(path)
    return path


def test_edits_keep_format(tmp_path):
    m = make_master(tmp_path / "Master_EN.docx")
    out = tmp_path / output_name("en", "Data Analyst", "Some/Co", prefix="AlexChen")
    rep = apply_edits(m, [
        {"replace": {"old": "Tracked 80+", "new": "Tracked and prioritised 80+"}},
        {"replace": {"old": "Reporting: Built", "new": "Reporting: Designed"}},     # spans two runs
        {"delete_paragraph": "Prepared slides"},
        {"swap_paragraphs": {"a": "Pipeline Analysis", "b": "Cost Reporting"}},
        {"replace": {"old": "not in the document", "new": "x"}},
    ], out)
    assert out.name == "AlexChen_DataAnalyst_SomeCo.docx"
    assert rep[-1].startswith("MISS")
    texts = [p.text for p in iter_paragraphs(Document(str(out))) if p.text]
    assert texts[0].startswith("Cost Reporting: Designed")
    assert "prioritised" in texts[1] and not any("slides" in t for t in texts)
    p = [p for p in iter_paragraphs(Document(str(out))) if p.text.startswith("Pipeline")][0]
    assert p.runs[0].bold and not p.runs[1].bold
    assert set(style_fingerprint(out)) <= set(style_fingerprint(m))


def test_chinese_name():
    assert output_name("zh", "数据分析师", "某/科技", prefix="陈晓") == "陈晓_数据分析师_某科技.docx"


def test_check_flags_banned_terms(tmp_path, monkeypatch):
    monkeypatch.setattr(check_mod, "load_preferences",
                        lambda: {"resume_rules": {"banned_terms": ["Power BI"], "max_pages": {"en": 1}}})
    d = Document()
    d.add_paragraph("Python, SQL, Power BI")
    f = tmp_path / "AlexChen_DataAnalyst_MockCo.docx"
    d.save(f)
    assert any("Power BI" in i for i in check(f))


def test_example_runs_end_to_end(tmp_path):
    """The shipped example edit list applies cleanly to the shipped example master."""
    spec = ROOT / "examples" / "edits.example.yaml"
    out = main(str(spec), out_dir=str(tmp_path))
    assert out.exists()
    n_edits = len(yaml.safe_load(spec.read_text(encoding="utf-8"))["edits"])
    assert n_edits >= 3
    assert check(out, ROOT / "profile" / "example" / "masters" / "AlexChen_Master_EN.docx") == []
