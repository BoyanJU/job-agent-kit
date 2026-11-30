# Architecture

## Three layers

| Layer | Where | Who runs it | Why separate |
|---|---|---|---|
| Data | `profile/<you>/` | nobody — it is just files | Personal data stays in one git-ignored folder; the code never hard-codes a person |
| Rules | `START.md`, `skills/*/SKILL.md` | any LLM agent | Plain Markdown works with every model; changing the workflow means editing text, not code |
| Tools | `src/jobagent/` | Python (optional) | Deterministic work LLM agents are bad at: editing Word files without breaking layout, file uploads, form loops with hard limits |

`jobagent.paths` decides which profile is active: `$JOBAGENT_PROFILE`, else `profile/me/` (if it has `preferences.yaml`), else `profile/example/`.

## End-to-end flow

```mermaid
sequenceDiagram
    actor U as You
    participant A as LLM agent
    participant P as Python tools
    participant S as Job site
    U->>A: "find jobs" / send JD
    A->>S: search, open postings, verify links
    A->>U: shortlist with scores and time match
    U->>A: "tailor for job X"
    A->>A: JD breakdown, write edits.yaml (facts from experience.md only)
    A->>P: resume.build edits.yaml
    P-->>A: tailored .docx (+ resume.check PASS)
    A->>S: fill form from answers.md, upload resume
    Note over A,S: stops on the final page — never clicks Submit
    A->>U: hand-off list (private fields, manual uploads, declarations)
    U->>S: review and Submit
```

## Why an edit list instead of letting the model rewrite the resume

LLMs regenerate documents: fonts change, tables collapse, a two-column header becomes plain text, page length drifts.
`resume.build` only changes the text inside existing runs (`replace_in_paragraph` keeps the formatting of the run where the match starts, even across run boundaries), deletes or swaps whole paragraphs, and never creates new formatting. `resume.check` then compares the font/size/bold combinations with the master and fails if any new one appears.

Side effects of this design: every change is reviewable as a short YAML diff, and any model that can write YAML can drive it.

## Uploads (`upload/uploader.py`)

| Problem | Strategy |
|---|---|
| "Upload" button opens an OS dialog agents cannot control | never click it; set `<input type=file>` directly |
| Input hidden, in an iframe or a Shadow DOM | search every frame, hidden elements included; pick the input by nearby text (`hint`) |
| No input until a button is clicked | intercept Playwright's file chooser |
| Drag-and-drop only | dispatch `dragenter/dragover/drop` with a `DataTransfer` |
| PDF-only / size limits | read `accept`, convert .docx → PDF (LibreOffice), compress |
| Value set but page does not react | fire `input`/`change`, then verify the file name appears |
| Still failing | screenshot + hand-off note, move on (no infinite retries) |

Covered by `tests/test_upload.py` with one fixture page per case.

## LinkedIn safety design (`linkedin/easy_apply.py`)

- `stop_before_submit` must be `true`; `run_easy_apply` raises otherwise, and it returns as soon as a Submit button is visible.
- Daily cap from `applications.csv`; random delays between steps.
- Runs in the user's own persistent browser profile; the user logs in by hand.
- Only visible fields are filled; existing values are never overwritten; unknown questions stop the run and are listed.
- All selectors are in `config/linkedin.yaml`.

These measures keep the user in control and limit damage from mistakes. They do not make automation permitted under LinkedIn's terms — see `DISCLAIMER.md`.

## Extending

- **New task:** add `skills/<name>/SKILL.md` (front matter `name`, `description`) and a row in `START.md` step 4.
- **New site with odd uploads:** add a fixture page to `tests/fixtures/` and a test; extend `uploader.py` if needed.
- **Calling a model API directly:** read the SKILL.md as the system prompt, ask the model for `edits.yaml`, pass it to `resume.build.main`. Not built in yet; contributions welcome.
