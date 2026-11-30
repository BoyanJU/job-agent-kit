"""Build LinkedIn job-search links from your preferences (Easy Apply filter on).

  python -m jobagent.linkedin.search

It only builds URLs and, optionally, reads the result cards from a page you are already
logged in to. It does not call any private LinkedIn API.
"""
from __future__ import annotations

from urllib.parse import urlencode

from jobagent.paths import load_preferences, load_tool_config


def search_urls() -> list[tuple[str, str, str]]:
    """Return [(direction, keyword, url)] for every English keyword of every direction."""
    prefs = load_preferences()
    s = load_tool_config("linkedin")["search"]
    out = []
    for d, conf in prefs.get("directions", {}).items():
        for kw in conf.get("keywords_en", []):
            q = {"keywords": kw, "location": s["location"], "geoId": s["geo_id"],
                 "f_JT": ",".join(s["job_types"]), "f_TPR": s["posted_within"]}
            if s["easy_apply_only"]:
                q["f_AL"] = "true"
            out.append((d, kw, "https://www.linkedin.com/jobs/search/?" + urlencode(q)))
    return out


def collect_jobs(page, url: str, limit: int = 25) -> list[dict]:
    """Read result cards (title, company, link) from a logged-in results page.
    Returns [] if LinkedIn changed its markup."""
    page.goto(url)
    page.wait_for_timeout(3000)
    cards = page.locator("li[data-occludable-job-id], div.job-card-container").all()[:limit]
    jobs = []
    for c in cards:
        try:
            title = c.locator("a.job-card-list__title, a.job-card-container__link").first
            jobs.append({
                "title": title.inner_text().strip().split("\n")[0],
                "company": c.locator(".artdeco-entity-lockup__subtitle, "
                                     ".job-card-container__primary-description").first.inner_text().strip(),
                "url": "https://www.linkedin.com" + (title.get_attribute("href") or "").split("?")[0],
            })
        except Exception:
            continue
    return jobs


if __name__ == "__main__":
    for d, kw, u in search_urls():
        print(f"[{d}] {kw}\n  {u}")
