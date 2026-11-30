---
name: web-apply
description: Fill a company's online application form (e.g. China campus-recruiting portals) from the answer book, upload files reliably, and stop before submitting. Use for "fill this application", "填网申", or whenever a form needs a file upload.
---

# Fill an online application

## Rules
- Answers only from `profile/me/answers.md` (and the tailored resume). `[SELF]` / `[SENSITIVE]` → leave blank, add to the hand-off list.
- Unknown field: ask the user **once**, then append it to the "Learned fields" table at the end of `answers.md`.
- The user registers and logs in. Never type passwords. **Never click the final Submit / 提交.**
- Do not tick declarations/consents ("I confirm…", 本人承诺) on the user's behalf — list them for the user.

## 1. Before starting
Score ≥ `scoring.tailor_threshold` → use the tailored resume (`tailor-resume`); otherwise the master. Have a PDF ready.

## 2. Fill section by section
For each field: look up the label in `answers.md` (Chinese or English label; synonyms such as 手机/联系电话/mobile are fine).
For long text boxes, respect the character limit (use the short version of descriptions when it is ≤ 200 characters).
Open-ended questions (why this company, self-evaluation): draft from `experience.md` only and show the draft to the user.

## 3. Uploading files (where agents usually get stuck)
1. **Do not click "Upload / Browse / 选择文件 / 上传".** It opens the OS file dialog, which you cannot see or control.
2. Find the `<input type="file">` element instead — it is often hidden, inside an iframe, or inside a drop zone.
   Use your browser tool's element search (include hidden elements) or run JavaScript: `document.querySelectorAll('input[type=file]')`.
3. Set the file on that input with your tool's file-upload action. With several inputs, choose by nearby text (简历 / 证件照 / 成绩单 / resume / photo).
4. Check `accept` and size limits first: convert .docx → PDF when only PDF is accepted; keep resumes ≤ 2 MB and photos ≤ 200 KB.
5. Verify: the file name, a thumbnail, or "upload successful" appears. If not, dispatch `change` and `input` events on the input and check again.
6. Two failures on the same field → screenshot, add "upload <file> manually at <section>" to the hand-off list, and continue with other fields.

With Python available, `jobagent.upload.uploader.upload_file(page, path, hint=...)` does steps 2–6 automatically
(hidden inputs, iframes, Shadow DOM, JS-created inputs, drop zones, PDF conversion and compression).

## 4. Hand off
Stop at the last page before Submit. Give the user: a screenshot, what was filled, fields left for them, files to upload by hand,
declarations to tick, and "please review and click Submit yourself". Update `applications.csv` → `form_filled`.
