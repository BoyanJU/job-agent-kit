# profile/

| Folder | What it is | In git? |
|---|---|---|
| `example/` | Fictional demo candidate **Alex Chen / 陈晓**. Everything works out of the box with it. | yes |
| `me/` | **Your** data. Create it by copying `example/` (or let the agent do it, see `START.md`). | **no** (git-ignored) |

The code uses `profile/me/` as soon as `profile/me/preferences.yaml` exists, otherwise `profile/example/`.
Set `JOBAGENT_PROFILE=profile/other` to switch to another folder.

Files in a profile:

| File | Purpose |
|---|---|
| `preferences.yaml` | target regions, directions & keywords, exclusions, scoring, cities, resume rules |
| `experience.md` | everything you have done — the only source of facts for tailoring |
| `answers.md` | answers to application-form fields (Chinese / English) |
| `linkedin_answers.yaml` | answers to LinkedIn Easy Apply questions |
| `masters/` | your master resumes (.docx) — the tool edits copies, never rewrites the layout |
| `output/`, `applications.csv` | generated resumes, hand-off screenshots, application tracker |

个人数据都放在 `profile/me/`，不会上传 GitHub。
