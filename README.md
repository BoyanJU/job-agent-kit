# job-agent-kit

**English** | [中文](README.zh-CN.md)

An open, model-agnostic job-application agent for students: it finds matching jobs, tailors your resume to each job description **without breaking its layout**, fills application forms and LinkedIn Easy Apply, handles tricky file uploads — and **always stops before Submit** so you stay in control.

Works with any AI agent that can read files and use a browser (Claude, ChatGPT agent, Codex, Cursor, Kimi, …). The optional Python tools add reliability where agents usually struggle.

> ⚠️ Automating LinkedIn is against its User Agreement and can get your account restricted. Read [DISCLAIMER.md](DISCLAIMER.md) before using the LinkedIn features.

---

## What it does

| Step | What happens | You do |
|---|---|---|
| 1. Find jobs | Searches by your directions and keywords, verifies every link is live, reads start date / duration / degree requirements, scores each job (0–100) | Pick the ones you like |
| 2. Tailor resume | Breaks down the JD, then writes an **edit list** that reorders, trims and rewords your real experience. Python applies it to your master `.docx` — fonts, tables and margins unchanged | Review the changes |
| 3. Apply | Fills company application forms from your answer book, or LinkedIn Easy Apply; uploads files even when the upload field is hidden or inside an iframe | Fill private fields, **click Submit yourself** |
| 4. Track | Logs every job in `applications.csv` | Update the status |

Rules built in: never submits, never invents experience, never types passwords or ID numbers, at most 10 LinkedIn applications a day.

## How it works

```mermaid
flowchart LR
    subgraph Data["Your data (profile/me/, never uploaded)"]
        P[preferences.yaml]
        E[experience.md]
        A[answers.md]
        M[masters/*.docx]
    end
    subgraph Rules["Rules (skills/*.md) — read by any LLM agent"]
        F[find-jobs]
        T[tailor-resume]
        W[web-apply]
        L[linkedin-apply]
    end
    subgraph Tools["Optional Python tools (src/jobagent)"]
        B[resume.build + check]
        U[upload.uploader]
        LA[linkedin.easy_apply]
    end
    P --> F
    E --> T
    F -->|shortlist| T
    T -->|edits.yaml| B
    M --> B
    B -->|tailored resume| W
    B -->|tailored resume| L
    A --> W
    A --> L
    W --> U
    L --> LA
    U --> H([Stops before Submit: you review and submit])
    LA --> H
```

The LLM does the judgement and the wording; Python does the hands-on work. They meet in one small file format, `edits.yaml`, so you can swap the model without touching anything else. Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quick start (agent, no install)

1. Open an AI agent that can browse the web and read/write files.
2. Paste this:

   > Fetch https://github.com/BoyanJU/job-agent-kit, read `START.md`, and follow it to set me up. Keep the whole repository (skills, profile, src), not just one file. Then tell me what you need from me.

3. Send your resume when asked (remove your ID number, address and phone first). The agent creates `profile/me/` from it.
4. Ask for things in plain words: *"find 3 Singapore internships for today"*, *"tailor my resume for this JD: …"*, *"fill this application"*.

Want to look around first? Everything works with the built-in fictional candidate **Alex Chen / 陈晓** in `profile/example/`.

## Local install (optional, recommended for resumes and uploads)

```bash
git clone https://github.com/BoyanJU/job-agent-kit.git
cd job-agent-kit
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt      # also installs this package (pip install -e .)
playwright install chromium
pytest -q                            # 19 passed
```
LibreOffice is optional (used for .docx → PDF and page counts).

Try it on the example candidate:
```bash
python -m jobagent.resume.build examples/edits.example.yaml
python -m jobagent.resume.check profile/example/output/AlexChen_CreditRiskAnalystIntern_ExampleBank.docx \
       --master profile/example/masters/AlexChen_Master_EN.docx
python -m jobagent.linkedin.search
```

| Command | Purpose |
|---|---|
| `python -m jobagent.resume.build <edits.yaml>` | Apply an edit list to a master resume, layout preserved |
| `python -m jobagent.resume.check <docx> --master <docx>` | Page count, banned words, font changes, file name |
| `python -m jobagent.linkedin.search` | LinkedIn search links (Easy Apply filter) from your preferences |
| `python -m jobagent.linkedin.easy_apply <url> <resume.pdf>` | Fill one Easy Apply in your own Chrome window; stops before Submit |

## The edit list (`edits.yaml`)

The contract between any LLM and the Python tools:

```yaml
master: AlexChen_Master_EN.docx        # file in profile/<you>/masters/
role: Credit Risk Analyst Intern
company: ExampleBank
edits:
  - replace: {old: "Financial analysis, budgeting & forecasting, audit, credit risk",
              new: "Credit risk, financial analysis, audit, budgeting & forecasting"}
  - swap_paragraphs: {a: "Audit Procedures:", b: "Data Reconciliation:"}
  - delete_paragraph: "Built a weekly Excel report of staff hours"
```
`old` must be copied exactly from the master. Output: `profile/<you>/output/<prefix>_<role>_<company>.docx`.

## Repository layout

```
START.md                 entry point for the AI agent
skills/                  find-jobs · tailor-resume · web-apply · linkedin-apply (SKILL.md each)
profile/example/         fictional candidate Alex Chen / 陈晓 (preferences, experience, answers, masters)
profile/me/              your data — created by you or the agent, git-ignored
config/linkedin.yaml     LinkedIn search filters, daily cap, page selectors
src/jobagent/            resume build/check, robust uploader, LinkedIn Easy Apply, answer book, tracker
examples/                runnable edits.yaml
tests/                   19 tests: 6 upload widgets, a mock Easy Apply flow, resume editing
tools/                   generator for the example master resumes
docs/ARCHITECTURE.md     design notes
```

## Privacy

- Your data lives only in `profile/me/`, which is in `.gitignore`. Do not remove that line, and do not upload `profile/me/` anywhere.
- If you use a cloud agent, remove ID numbers, home address and phone number from the resume you send it.
- Passwords are never stored or typed by the tool.

## Limitations

- LinkedIn and application portals change their pages; selectors live in `config/linkedin.yaml` so they are easy to update.
- The LinkedIn tool has been tested against a mock page, not against your account. Watch the first runs.
- PDF-only resumes: converting to `.docx` may change the layout. Keep a Word master if you can.

## Contributing

Issues and pull requests are welcome. Please run `pytest -q` before opening a PR and never include real personal data in examples or tests.

## Acknowledgments

Inspired by [linkedin-apply-for-agents](https://github.com/PoetCoderJun/linkedin-apply-for-agents) (MIT), which showed that a job-application workflow can be packaged as skills for any browser-capable agent. This project is an independent implementation with a different focus: stop-before-submit, layout-preserving resume tailoring, and Chinese campus-recruiting forms.

## License

[MIT](LICENSE) © 2026 Boyan Ju. Not affiliated with LinkedIn, OpenAI, Anthropic or any company mentioned.
