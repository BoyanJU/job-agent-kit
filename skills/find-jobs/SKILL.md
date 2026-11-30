---
name: find-jobs
description: Find, verify and score new job postings that match the user's preferences; output a shortlist and log it. Use for "find jobs", "daily recommendations", "找岗位", "推荐岗位".
---

# Find jobs

Goal: for each line in `preferences.yaml` → `lines`, find `daily_quota` new, live, matching postings.
Every company, title, link and date must come from a page you actually opened. Do not apply, log in or register here.

## 1. Read
- `profile/me/preferences.yaml` — lines, directions + keywords, exclusions, scoring, cities, priority companies
- `profile/me/experience.md` — for skill matching
- `profile/me/applications.csv` — skip company + role pairs already listed

## 2. Search
- Search each direction's keywords for each line; at least 6 different searches per line.
- Sources: company career pages first, then job boards. For LinkedIn, the search URL format is
  `https://www.linkedin.com/jobs/search/?keywords=<kw>&location=<place>&f_AL=true&f_JT=I&f_TPR=r86400`
  (`f_AL=true` Easy Apply only, `f_JT=I` internship, `r86400` past 24 h), or run `python -m jobagent.linkedin.search`.
- Skip pages that need a login. Only recommend a specific role, never a general announcement.

## 3. Verify the link (required)
Open the posting (and the apply page if separate). Treat as dead and drop it when: 404, redirect to a job list,
"no longer accepting applications", "position filled", "expired", "已截止", or an aggregator whose expiry date has passed.
Record: `live-official`, `live-aggregator` or `unverified` (+ date).

## 4. Read the time requirements
Start date, duration, full-time or days per week, degree level and graduation cohort. Write "not stated" when missing; do not guess.
Compare with the user's availability: ✅ compatible / ⚠️ partial conflict / ❌ conflict. Conflicts lower the score; ❌ only shown when there are not enough others.

## 5. Filter and score
Drop exclusions, dead links and duplicates. Score with `scoring.weights` (total 100). Keep the top `daily_quota` per line.
If fewer are found, say "only N found today" — never pad the list.

## 6. Output
One table per line:
Company | Role | City | Score | Why it fits | Time requirements | Time match | Suggested direction | Link | Link check | Deadline
Then at most 3 lines of notes. End with: "Reply 'tailor: <company> <role>' to tailor the resume."

## 7. Log
Append one row per recommended job to `profile/me/applications.csv` with status `not_applied`
(or `python -c "from jobagent.common import tracker; tracker.log({...})"`).
