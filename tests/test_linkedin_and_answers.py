from pathlib import Path

import pytest
from docx import Document
from playwright.sync_api import sync_playwright

from jobagent.common.answers import AnswerBook
from jobagent.linkedin.easy_apply import _cfg, run_easy_apply
from jobagent.linkedin.search import search_urls
from jobagent.paths import ROOT

FIX = Path(__file__).parent / "fixtures"

MD = """
## Basic
| Field | Answer |
|---|---|
| 姓名 | 陈晓 |
| 证件号码 | [SENSITIVE] |
| 性别 | [SELF] |
| 证件照 | [ASK] |
| 政治面貌 | 【本人现填】 |
## Contact
| Field | Answer |
|---|---|
| 邮箱 | alex.chen@example.com |
| 意向城市 | 上海、深圳 |
## Learned fields
| Date | Field | Answer | First seen at |
|---|---|---|---|
| 2026-11-04 | 实习证明人联系方式 | 留空（非必填） | Example Bank |
"""

YAML = """
contact:
  first name: Alex
  email: alex.chen@example.com
  mobile phone number: "[ASK]"
work_authorization:
  legally authorized to work in singapore: "Yes"
"""


@pytest.fixture
def book(tmp_path):
    md = tmp_path / "answers.md"
    md.write_text(MD, encoding="utf-8")
    y = tmp_path / "linkedin_answers.yaml"
    y.write_text(YAML, encoding="utf-8")
    return AnswerBook.load(md, y)


def test_lookup_rules(book):
    assert book.lookup("姓名*").value == "陈晓"
    assert book.lookup("电子邮箱").value == "alex.chen@example.com"
    assert book.lookup("Email address").value == "alex.chen@example.com"
    assert book.lookup("证件号码").status == "self_fill"
    assert book.lookup("性别：").status == "self_fill"
    assert book.lookup("政治面貌").status == "self_fill"          # Chinese marker still works
    assert book.lookup("证件照").status == "ask"
    assert book.lookup("实习证明人联系方式").value.startswith("留空")
    assert book.lookup("期望城市").value.startswith("上海")
    assert book.lookup("Favourite colour").status == "unknown"


def test_remember_appends(book):
    book.remember("是否接受笔试城市调剂", "是", "TestCo")
    assert AnswerBook.load(book.md_path).lookup("是否接受笔试城市调剂").value == "是"


def test_example_profile_loads():
    ex = ROOT / "profile" / "example"
    b = AnswerBook.load(ex / "answers.md", ex / "linkedin_answers.yaml")
    assert b.lookup("姓名").value == "陈晓"
    assert b.lookup("First name").value == "Alex"
    assert b.lookup("手机号").status == "self_fill"


def test_search_urls():
    urls = search_urls()
    assert urls and all("f_AL=true" in u and "geoId=" in u for _, _, u in urls)


def test_easy_apply_stops_before_submit(book, tmp_path):
    cv = tmp_path / "AlexChen_FinanceDataAnalyst_MockCo.docx"
    Document().save(cv)
    cfg = _cfg()
    cfg["apply"]["delay_seconds"] = [0, 0.1]
    cfg["apply"]["prefer_pdf"] = False
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        rep = run_easy_apply(page, (FIX / "easy_apply_mock.html").as_uri(), cv, book, cfg)
        assert not rep.reached_submit and "Mobile phone number" in rep.ask     # [ASK] -> stop and ask
        assert page.input_value("#fn") == "Alex" and rep.uploaded

        book.entries["mobile phone number"] = "+65 0000 0000"                  # answered once
        rep = run_easy_apply(page, (FIX / "easy_apply_mock.html").as_uri(), cv, book, cfg)
        assert rep.reached_submit, rep.note
        assert page.is_checked("#y")
        assert page.evaluate("window.submitted === true") is False            # never clicks Submit
        b.close()


def test_submit_guard(book, tmp_path):
    cfg = _cfg()
    cfg["apply"]["stop_before_submit"] = False
    with pytest.raises(ValueError):
        run_easy_apply(None, "about:blank", tmp_path / "x.pdf", book, cfg)


def test_not_easy_apply(book, tmp_path):
    (tmp_path / "x.html").write_text("<button class='jobs-apply-button'>Apply on company website</button>")
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        rep = run_easy_apply(page, (tmp_path / "x.html").as_uri(), tmp_path / "none.pdf", book, _cfg())
        assert rep.external
        b.close()
