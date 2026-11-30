"""Generate the example master resumes for the fictional candidate Alex Chen / 陈晓.

  python tools/make_example_masters.py

All people, companies and numbers here are invented (Contoso, Fabrikam, Northwind... are
standard fictional company names). Replace them with your own master resumes in profile/me/masters/.
"""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

OUT = Path(__file__).resolve().parents[1] / "profile" / "example" / "masters"


def _font(run, name, size, bold=False, east_asia=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    fonts.set(qn("w:eastAsia"), east_asia or name)


def _rule(p):
    ppr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "404040")):
        b.set(qn(k), v)
    bdr.append(b)
    ppr.append(bdr)


class Builder:
    def __init__(self, font, ea=None, size=10.5):
        self.doc = Document()
        self.font, self.ea, self.size = font, ea, size
        sec = self.doc.sections[0]
        sec.top_margin = sec.bottom_margin = Cm(1.5)
        sec.left_margin = sec.right_margin = Cm(1.8)
        self.width = sec.page_width - sec.left_margin - sec.right_margin

    def _p(self, space_after=1):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.space_before = Pt(0)
        return p

    def name(self, text, contact):
        p = self._p(2)
        _font(p.add_run(text), self.font, 18, True, self.ea)
        p = self._p(6)
        _font(p.add_run(contact), self.font, 9.5, False, self.ea)

    def section(self, title):
        p = self._p(3)
        p.paragraph_format.space_before = Pt(6)
        _font(p.add_run(title), self.font, 11.5, True, self.ea)
        _rule(p)

    def entry(self, left, right, sub=None):
        p = self._p(0)
        p.paragraph_format.tab_stops.add_tab_stop(self.width, WD_TAB_ALIGNMENT.RIGHT)
        _font(p.add_run(left), self.font, self.size, True, self.ea)
        _font(p.add_run("\t" + right), self.font, self.size, True, self.ea)
        if sub:
            p = self._p(1)
            r = p.add_run(sub)
            _font(r, self.font, self.size, False, self.ea)
            r.italic = True

    def bullet(self, label, text):
        p = self.doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(1)
        if label:
            _font(p.add_run(label), self.font, self.size, True, self.ea)
        _font(p.add_run(text), self.font, self.size, False, self.ea)

    def line(self, label, text):
        p = self._p(1)
        _font(p.add_run(label), self.font, self.size, True, self.ea)
        _font(p.add_run(text), self.font, self.size, False, self.ea)

    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(path)
        print("wrote", path)


def english():
    b = Builder("Calibri")
    b.name("Alex Chen", "Singapore | alex.chen@example.com | +65 0000 0000 | linkedin.com/in/alex-chen-example")
    b.section("SUMMARY")
    b.line("", "Business analytics master's student with an accounting background and two internships in audit and "
               "fintech consulting; turns financial and operational data into decisions using Python, SQL and Tableau.")
    b.section("SKILLS")
    b.line("Tools: ", "Python (pandas, scikit-learn), SQL, R, Tableau, Advanced Excel")
    b.line("Domain: ", "Financial analysis, budgeting & forecasting, audit, credit risk")
    b.section("EXPERIENCE")
    b.entry("Contoso Advisory, Shanghai", "Jun 2025 - Sep 2025", "Fintech Consulting Intern")
    b.bullet("Pipeline Analysis: ", "Tracked 80+ sales opportunities and estimated win rates and contract values to support resource planning")
    b.bullet("Cost Reporting: ", "Built a weekly Excel report of staff hours by project, cutting manual consolidation time by 30%")
    b.entry("Fabrikam Audit LLP, Shanghai", "Nov 2024 - Feb 2025", "Audit Intern")
    b.bullet("Audit Procedures: ", "Performed substantive testing on revenue, receivables and fixed assets for 4 clients")
    b.bullet("Data Reconciliation: ", "Reconciled ledger data with VLOOKUP and pivot tables and resolved 60+ discrepancies")
    b.section("PROJECTS")
    b.entry("Loan Default Prediction (course project, individual)", "Oct 2026")
    b.bullet("", "Compared logistic regression, CART and random forest on 20,000 loans; raised bad-loan recall from 5% to 60% on a balanced sample")
    b.entry("Retail Sales Dashboard (course project, team of 4)", "Sep 2026")
    b.bullet("", "Designed the revenue and margin pages of a Tableau dashboard covering 3 years of store data")
    b.section("EDUCATION")
    b.entry("Nanyang Technological University, Singapore", "Jul 2026 - Jun 2027", "MSc Business Analytics")
    b.entry("Example University of Finance, China", "Sep 2022 - Jun 2026", "Bachelor of Accounting; GPA 3.7/4.0")
    b.save(OUT / "AlexChen_Master_EN.docx")


def chinese():
    b = Builder("Calibri", ea="宋体")
    b.name("陈晓", "电话：000-0000-0000 | 邮箱：alex.chen@example.com | 求职意向：财务分析 / 数据分析")
    b.section("教育背景")
    b.entry("南洋理工大学（新加坡）  商业分析 硕士", "2026.07 - 2027.06")
    b.line("核心课程：", "数据管理与可视化、商业分析与机器学习、统计应用")
    b.entry("示例财经大学  会计学 本科", "2022.09 - 2026.06")
    b.line("学业表现：", "GPA 3.7/4.0，专业前 15%；校级一等奖学金")
    b.section("实习经历")
    b.entry("Contoso 咨询（上海）  金融科技咨询实习生", "2025.06 - 2025.09")
    b.bullet("商机分析：", "跟踪 80+ 个销售商机，测算项目胜率与预期合同金额，支持团队资源规划。")
    b.bullet("成本报表：", "搭建按项目统计员工工时的周报 Excel 模板，人工汇总时间减少 30%。")
    b.entry("Fabrikam 会计师事务所（上海）  审计实习生", "2024.11 - 2025.02")
    b.bullet("审计程序：", "参与 4 家客户收入、应收账款、固定资产的实质性程序。")
    b.bullet("数据核对：", "运用 VLOOKUP、数据透视表核对账务数据，解决差异 60+ 个。")
    b.section("项目经历")
    b.entry("贷款违约预测（课程项目，独立完成）", "2026.10")
    b.bullet("", "基于 2 万笔贷款对比逻辑回归、决策树、随机森林，平衡样本后坏账识别率由 5% 提升至 60%。")
    b.entry("零售销售看板（课程项目，4 人小组）", "2026.09")
    b.bullet("", "负责 Tableau 看板的收入与毛利页面设计，覆盖 3 年门店数据。")
    b.section("技能证书")
    b.line("工具：", "Python、SQL、R、Tableau、Excel")
    b.line("语言：", "雅思 7.0，CET-6")
    b.save(OUT / "陈晓_母版_中文.docx")


if __name__ == "__main__":
    english()
    chinese()
