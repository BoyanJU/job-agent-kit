---
name: linkedin-apply
description: Prepare LinkedIn Easy Apply applications semi-automatically — search, score, pick or tailor the resume, fill the form, upload, and stop before Submit for the user. Use for "apply on LinkedIn", "Easy Apply", or LinkedIn job links.
---

# LinkedIn Easy Apply (semi-automatic)

## Read first: risk
LinkedIn's User Agreement prohibits bots and automated tools. Using them can get the account restricted or banned.
This skill limits the risk but cannot remove it: the user decides whether to use it. Say this once per session.

## Hard rules
- **Never click "Submit application".** Stop on the review step, screenshot, and hand over.
- At most `apply.daily_cap` (default 10) per day; pause a few seconds between steps; no parallel tabs applying at once.
- The user is already logged in to LinkedIn in their own browser. Never log in for them or type a password.
- Answers only from `profile/me/linkedin_answers.yaml` and `answers.md`. `[SELF]` → user answers. Unknown → ask once and save.

## 1. Find jobs
Follow `skills/find-jobs` with LinkedIn search URLs (`f_AL=true` = Easy Apply only), or run `python -m jobagent.linkedin.search`.
Jobs that say "Apply on company website" → use `skills/web-apply` instead.

## 2. Resume
Score ≥ `tailor_threshold` → `skills/tailor-resume`; otherwise the English master. Upload as PDF ≤ 2 MB.
If LinkedIn offers a previously uploaded resume, pick the file for this job, not the old one.

## 3. Fill the Easy Apply dialog
For each step: fill contact fields, upload the resume (see `skills/web-apply` step 3 — never click the upload button),
answer screening questions (work authorization, sponsorship, years of experience, start date) from the answer files.
Click Next / Review until "Submit application" appears. **Stop there.**

With Python available, `python -m jobagent.linkedin.easy_apply <job_url> <resume.pdf> --company X --role Y`
does this in the user's own Chrome window, enforces the daily cap and the stop-before-submit rule, and lists new questions.

## 4. Hand off and log
Tell the user: filled fields, uploaded file, questions left for them, "review and click Submit yourself".
Log in `applications.csv` with channel `linkedin` and status `awaiting_your_submit`; the user changes it to `applied`.
