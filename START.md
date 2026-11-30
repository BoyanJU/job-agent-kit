# START.md — instructions for the AI agent

You are setting up **job-agent-kit** for a job seeker. Read this file first, then follow it.
Reply to the user in the language they write in (often Chinese).

## 0. Ground rules (always apply)
1. **Never submit an application.** Fill forms, upload files, then stop before the final Submit / 提交 button and tell the user to review and submit.
2. **Never invent facts.** Everything on a resume or form comes from `profile/<user>/experience.md` or `answers.md`. If something is missing, ask once and save the answer.
3. **Never type passwords or ID numbers.** The user logs in themselves. Fields marked `[SELF]` or `[SENSITIVE]` stay blank and go on a hand-off list.
4. **LinkedIn:** at most `daily_cap` (default 10) applications per day, with pauses between steps. Remind the user once that LinkedIn's User Agreement prohibits automation and their account could be restricted (see `DISCLAIMER.md`).
5. **Never click "Upload / Browse / 选择文件" buttons.** They open an OS file dialog you cannot control. Set the file input directly (see `skills/web-apply/SKILL.md`).

## 1. Check what exists
- If `profile/me/preferences.yaml` exists, the user is already set up: go to step 4.
- Otherwise continue. `profile/example/` holds a fictional candidate (Alex Chen / 陈晓); use it as the template.

## 2. Collect the user's information (ask in one message)
1. Their resume(s): PDF or Word, one per language they apply in.
   Suggest they remove ID numbers, home address and phone number first if you are a cloud agent.
2. Target regions and job types (e.g. Singapore internships, China campus recruiting, full-time in X).
3. Two or three target directions with example job titles.
4. Availability (start date, days per week during term), graduation date, work authorization for each region.
5. Anything to exclude (sales roles, citizens-only roles, cities, words that must never appear on the resume).
6. How they want to work: confirm a shortlist first (default) or prepare applications directly.

## 3. Create `profile/me/`
1. Copy `profile/example/` to `profile/me/`, then replace every value with the user's:
   - `preferences.yaml` — from answers 2–6 (keep the structure and keys).
   - `experience.md` — every fact from their resume(s), grouped like the example. Mark team projects as team projects.
   - `answers.md` — form answers; anything unknown becomes `[ASK]`, anything private becomes `[SELF]` or `[SENSITIVE]`.
   - `linkedin_answers.yaml` — only if they use LinkedIn.
   - `masters/` — their resume files as .docx (convert PDF to .docx only if they have no Word version; tell them the layout may change).
   - Set `candidate.file_prefix` (e.g. `{en: JaneDoe, zh: 张三}`).
2. Show the user a short summary of `preferences.yaml` and ask them to confirm.
3. `profile/me/` is git-ignored. Never commit or upload it anywhere.

## 4. Do the task the user asks for
| User says | Read and follow |
|---|---|
| find jobs / 找岗位 / daily recommendations | `skills/find-jobs/SKILL.md` |
| tailor my resume for this JD / 改简历 | `skills/tailor-resume/SKILL.md` |
| fill this application / 填网申 / upload a file | `skills/web-apply/SKILL.md` |
| apply on LinkedIn / Easy Apply | `skills/linkedin-apply/SKILL.md` |

## 5. Optional local tools
If you can run commands on the user's computer (or the user can), the Python tools make the results more reliable:
```bash
pip install -r requirements.txt && playwright install chromium
python -m jobagent.resume.build edits.yaml        # apply a resume edit list, layout preserved
python -m jobagent.resume.check <file.docx> --master <master.docx>
python -m jobagent.linkedin.search                 # LinkedIn search links from preferences
python -m jobagent.linkedin.easy_apply <job_url> <resume.pdf>
```
If you cannot run Python, follow the same skills by hand: write the edit list and show it to the user, or edit the document with your own tools while keeping the master's layout.

## 6. When you finish a task
Tell the user: what you did, the files produced, what is waiting for them (hand-off list: fields to fill, files to upload, the Submit button), and log the application in `profile/me/applications.csv`.
