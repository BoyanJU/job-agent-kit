---
name: tailor-resume
description: Tailor the user's master resume to a job description by writing an edit list (edits.yaml) that only reorders, trims and rewords real experience; keep the master's layout. Use for "tailor my resume", "改简历", or when the user sends a JD.
---

# Tailor resume

Principle: **only reorganise, trim and reword what is in `experience.md`. Never invent.**
The output is an edit list that Python applies to the master `.docx`, so fonts, tables and margins never change.

## 1. Inputs
- The job description (text, screenshot or link — open links; if a link fails, ask for the text).
- Before tailoring: confirm the posting is live and note its time requirements (see `find-jobs` steps 3–4). If it is dead, stop and say so.

## 2. Read
- `profile/me/experience.md` (facts), `profile/me/preferences.yaml` (directions, `resume_rules`, `candidate.file_prefix`)
- The master: `profile/me/masters/<directions.X.master_en or master_zh>`. Read its text so `old` strings match exactly.

## 3. Choose language and direction
Language from the job's region/JD language. Direction = the one whose keywords best match the JD's main duties; say why.

## 4. Break down the JD
Table for the user (not on the resume): JD requirement | type (hard skill / tool / domain / soft) | evidence in experience.md | match (strong / weak / none).
"None" items are gaps: never add them to the resume; give one line of advice for the interview or cover letter.

## 5. Write `edits.yaml`
```yaml
master: <master file name>
role: <role>
company: <company>
edits:
  - replace: {old: "<exact text copied from the master>", new: "<rewritten text>"}
  - delete_paragraph: "<text inside the paragraph to remove>"
  - delete_paragraph_after: {anchor: "<text>", count: 1}
  - swap_paragraphs: {a: "<start of paragraph A>", b: "<start of paragraph B>"}
```
Rules:
- `old` must be copied **character for character** from the master (including punctuation and spaces).
- `swap_paragraphs` swaps single paragraphs; to move a whole entry, swap its title and each of its bullets.
- Allowed: reorder bullets, merge/split sentences, use the JD's wording **when a real matching experience exists**, cut irrelevant half-sentences.
- Not allowed: new facts, numbers, tools or responsibilities; turning team work into solo work; terms in `resume_rules.banned_terms`.
- English: past-tense verbs, no "I", 1–2 lines per bullet. Keep the master's date formats.
- Length: within `resume_rules.max_pages`. Cut low-relevance bullets first, then projects.

## 6. Build and check
With Python: `python -m jobagent.resume.build edits.yaml` then
`python -m jobagent.resume.check <output.docx> --master <master.docx>`. Fix every `MISS` (usually `old` not exact) and every `FAIL`.
Without Python: apply the same edits with your document tools, keeping the master's formatting, and run the same checks by eye.
File name: `<file_prefix>_<role>_<company>.docx` (output in `profile/me/output/`). Offer a PDF copy for uploading.

## 7. Report (short)
1. Master + direction chosen and why  2. JD match table  3. Changes: added/rewritten/deleted/reordered, rewritten ones as "before → after"
4. Gaps + advice  5. Anything the user must confirm. Update the job's row in `applications.csv` to `resume_tailored`.
