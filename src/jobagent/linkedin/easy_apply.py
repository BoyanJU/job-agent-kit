"""LinkedIn Easy Apply, semi-automatic: open the job, fill the form, upload the resume,
then STOP before "Submit application" so you can review and submit yourself.

  python -m jobagent.linkedin.easy_apply <job_url> <resume.pdf> [--company X --role Y]

Design rules
  - Uses your own browser profile folder; you log in to LinkedIn once by hand. No passwords are stored.
  - Never clicks Submit. `stop_before_submit` in config/linkedin.yaml must be true; the code enforces it.
  - Daily cap + random delays protect your account. LinkedIn's User Agreement prohibits automated
    tools; using this can get your account restricted. See DISCLAIMER.md.
  - Unknown questions: it stops and lists them. Answer once in <profile>/linkedin_answers.yaml.
"""
from __future__ import annotations

import argparse
import random
from dataclasses import dataclass, field
from pathlib import Path

from jobagent.common import tracker
from jobagent.common.answers import AnswerBook
from jobagent.paths import ROOT, load_tool_config, profile_path
from jobagent.upload.uploader import handoff, upload_file


@dataclass
class StepReport:
    filled: list[str] = field(default_factory=list)
    self_fill: list[str] = field(default_factory=list)
    ask: list[str] = field(default_factory=list)
    uploaded: list[str] = field(default_factory=list)
    reached_submit: bool = False
    external: bool = False
    note: str = ""


def _cfg() -> dict:
    import copy
    return copy.deepcopy(load_tool_config("linkedin"))


def _pause(cfg, page):
    lo, hi = cfg["apply"]["delay_seconds"]
    page.wait_for_timeout(int(random.uniform(lo, hi) * 1000))


def _label_of(field_loc) -> str:
    return field_loc.evaluate("""el => {
        if (el.labels && el.labels[0]) return el.labels[0].innerText;
        const fs = el.closest('fieldset'); if (fs) { const l = fs.querySelector('legend'); if (l) return l.innerText; }
        const box = el.closest('div'); return box ? box.innerText.split('\\n')[0] : (el.getAttribute('aria-label') || '');
    }""").strip()


def fill_dialog(dialog, book: AnswerBook, rep: StepReport) -> None:
    """Fill visible text boxes, selects and radio groups in the current step. Never overwrites."""
    for inp in dialog.locator("input[type=text], input[type=tel], input[type=email], input:not([type]), textarea").all():
        if not inp.is_visible() or inp.input_value().strip():
            continue
        label = _label_of(inp)
        r = book.lookup(label)
        if r.status == "filled":
            inp.fill(r.value)
            rep.filled.append(label)
        elif r.status == "self_fill":
            rep.self_fill.append(label)
        else:
            rep.ask.append(label)
    for sel in dialog.locator("select").all():
        if not sel.is_visible():
            continue
        label = _label_of(sel)
        if (sel.evaluate("el => el.selectedIndex") or 0) > 0:
            continue
        r = book.lookup(label)
        if r.status == "filled":
            try:
                sel.select_option(label=r.value)
                rep.filled.append(label)
            except Exception:
                rep.ask.append(f"{label} (no option matching {r.value!r})")
        else:
            (rep.self_fill if r.status == "self_fill" else rep.ask).append(label)
    for fs in dialog.locator("fieldset").all():
        if not fs.is_visible() or fs.locator("input[type=radio]:checked").count():
            continue
        if not fs.locator("input[type=radio]").count():
            continue
        legend = fs.locator("legend").first.inner_text().strip() if fs.locator("legend").count() else ""
        r = book.lookup(legend)
        if r.status == "filled":
            opt = fs.get_by_label(r.value, exact=False)
            if opt.count():
                opt.first.check()
                rep.filled.append(legend)
                continue
        (rep.self_fill if r.status == "self_fill" else rep.ask).append(legend)


def _click_button(dialog, names: list[str]) -> str | None:
    for n in names:
        b = dialog.get_by_role("button", name=n, exact=False)
        if b.count() and b.first.is_enabled():
            b.first.click()
            return n
    return None


def run_easy_apply(page, job_url: str, resume: str | Path, book: AnswerBook, cfg: dict | None = None,
                   max_steps: int = 8) -> StepReport:
    cfg = cfg or _cfg()
    if cfg["apply"].get("stop_before_submit") is not True:
        raise ValueError("config/linkedin.yaml apply.stop_before_submit must be true")
    sel = cfg["selectors"]
    rep = StepReport()
    page.goto(job_url)
    page.wait_for_timeout(2500)
    btn = page.locator(sel["easy_apply_button"]).first
    btn_text = (btn.inner_text() + " " + (btn.get_attribute("aria-label") or "")).lower() if btn.count() else ""
    if "easy apply" not in btn_text and "快速申请" not in btn_text:
        rep.external = True
        rep.note = "Not an Easy Apply job: apply on the company site instead (see skills/web-apply)."
        return rep
    btn.click()
    dialog = page.locator(sel["dialog"]).first
    dialog.wait_for(timeout=10000)

    submit_names = [s.lower() for s in sel["submit_buttons"]]
    for _ in range(max_steps):
        _pause(cfg, page)
        if dialog.locator("input[type=file]").count() and not rep.uploaded:
            r = upload_file(page, resume, hint="resume cv 简历", max_mb=cfg["apply"]["resume_max_mb"],
                            prefer_pdf=cfg["apply"]["prefer_pdf"])
            if r.ok:
                rep.uploaded.append(Path(r.file).name)
            else:
                handoff(page, r)
                rep.note = f"Resume upload failed, screenshot saved for hand-off: {r.detail}"
        fill_dialog(dialog, book, rep)
        buttons = [b.inner_text().strip().lower() for b in dialog.get_by_role("button").all()]
        if any(any(s == b or s in b for s in submit_names) for b in buttons):
            rep.reached_submit = True          # STOP here. Never click it.
            return rep
        if rep.ask:
            rep.note = "Unknown required questions: answer them once, then run again."
            return rep
        if not _click_button(dialog, sel["next_buttons"]):
            rep.note = "No Next button found (a required field may be empty, or LinkedIn changed its layout)."
            return rep
        if dialog.locator(sel["error_text"]).count():
            rep.note = "The form reports an error: " + dialog.locator(sel["error_text"]).first.inner_text()
            return rep
    rep.note = "Too many steps; stopped."
    return rep


def main():
    ap = argparse.ArgumentParser(description="Semi-automatic LinkedIn Easy Apply (stops before Submit).")
    ap.add_argument("job_url")
    ap.add_argument("resume")
    ap.add_argument("--company", default="")
    ap.add_argument("--role", default="")
    ap.add_argument("--browser-profile", default=str(ROOT / "browser_profile"),
                    help="folder that keeps your browser login (git-ignored)")
    a = ap.parse_args()

    cfg = _cfg()
    if tracker.applied_today() >= cfg["apply"]["daily_cap"]:
        print(f"Daily cap of {cfg['apply']['daily_cap']} reached. Try again tomorrow.")
        return
    book = AnswerBook.load(profile_path("answers.md"), profile_path("linkedin_answers.yaml"))

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(a.browser_profile, headless=False, channel="chrome")
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("https://www.linkedin.com/feed/")
        if "login" in page.url or "authwall" in page.url:
            input("Log in to LinkedIn in the browser window, then press Enter here... ")
        rep = run_easy_apply(page, a.job_url, a.resume, book, cfg)
        print("\n=== Result ===")
        print("Filled:  ", rep.filled)
        print("Uploaded:", rep.uploaded)
        if rep.self_fill:
            print("Fill these yourself:", rep.self_fill)
        if rep.ask:
            print("New questions (add answers to linkedin_answers.yaml, they will be reused):")
            for q in rep.ask:
                print("  -", q)
        if rep.note:
            print("Note:", rep.note)
        status = "awaiting_your_submit" if rep.reached_submit else ("skip" if rep.external else "to_apply")
        tracker.log({"line": "linkedin", "channel": "linkedin", "company": a.company, "role": a.role,
                     "resume_file": ",".join(rep.uploaded), "status": status,
                     "todo_for_you": "; ".join(rep.self_fill + rep.ask + ([rep.note] if rep.note else [])),
                     "url": a.job_url})
        if rep.reached_submit:
            input("\nStopped at the final step. Review in the browser and click Submit YOURSELF. Press Enter to close... ")
        else:
            input("\nPress Enter to close the browser... ")
        ctx.close()


if __name__ == "__main__":
    main()
