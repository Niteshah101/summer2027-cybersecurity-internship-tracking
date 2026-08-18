#!/usr/bin/env python3
"""
update.py  —  the main loop that ties everything together.

Run order:
  1. Fetch every company's jobs (via ats.py)
  2. Filter down to cybersecurity SUMMER INTERNSHIPS (keywords in companies.py)
  3. Diff against last run's saved data -> find NEW postings
  4. Rewrite README.md from the current matches
  5. Save current matches to data/listings.json (this IS the "memory")
  6. Print a summary of what's new (GitHub Actions shows this in the log)

State lives in data/listings.json, committed back to the repo by the workflow.
That saved file is what lets us tell "new" from "already seen".
"""

import json
import os
import sys
from datetime import datetime, timezone

# Make sibling modules + the repo root importable regardless of where we run.
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from ats import fetch_company                       # noqa: E402
from companies import (                             # noqa: E402
    COMPANIES, INTERN_KEYWORDS, SECURITY_KEYWORDS, SUMMER_KEYWORDS,
    NO_SPONSORSHIP_PHRASES, WILL_SPONSOR_PHRASES,
)

# Paths (relative to repo root).
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
DATA_FILE = os.path.join(DATA_DIR, "listings.json")     # internal memory
WEB_DIR = os.path.join(ROOT, "web")
WEB_JSON = os.path.join(WEB_DIR, "data", "jobs.json")   # what the web app reads
README = os.path.join(ROOT, "README.md")


def classify_sponsorship(job, company):
    """Return 'none' | 'sponsors' | 'unknown' for a job."""
    # A company-level hard override wins if present.
    forced = company.get("sponsorship")
    if forced in ("none", "sponsors"):
        return forced
    text = f"{job.get('title','')} {job.get('location','')}".lower()
    if any(p in text for p in NO_SPONSORSHIP_PHRASES):
        return "none"
    if any(p in text for p in WILL_SPONSOR_PHRASES):
        return "sponsors"
    return "unknown"


# ---------------------------------------------------------------------------
# FILTER: keep only cybersecurity summer internships.
# ---------------------------------------------------------------------------
def matches_filters(job):
    text = f"{job.get('title','')} {job.get('location','')}".lower()

    is_intern   = any(k in text for k in INTERN_KEYWORDS)
    is_security = any(k in text for k in SECURITY_KEYWORDS)
    is_summer   = (not SUMMER_KEYWORDS) or any(k in text for k in SUMMER_KEYWORDS)

    return is_intern and is_security and is_summer


# ---------------------------------------------------------------------------
# STATE: load previously-seen jobs (returns {} on first ever run).
# ---------------------------------------------------------------------------
def load_previous():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # stored as {id: job}
        return {j["id"]: j for j in data.get("jobs", [])}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_current(jobs_by_id):
    os.makedirs(DATA_DIR, exist_ok=True)
    payload = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "count": len(jobs_by_id),
        "jobs": list(jobs_by_id.values()),
    }
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def write_web_json(jobs_by_id, new_ids):
    """Write the file the web app reads (web/data/jobs.json), with per-job
    is_new + sponsorship fields already baked in."""
    os.makedirs(os.path.dirname(WEB_JSON), exist_ok=True)
    jobs = []
    for jid, j in jobs_by_id.items():
        jobs.append({
            **j,
            "is_new": jid in new_ids,
            # sponsorship already added during the fetch loop (see main()).
            "sponsorship": j.get("sponsorship", "unknown"),
        })
    payload = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "count": len(jobs),
        "jobs": jobs,
    }
    with open(WEB_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# README: rebuild the markdown table from current matches.
# ---------------------------------------------------------------------------
def write_readme(jobs, new_ids):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Sort: company, then title, for a stable, readable table.
    jobs_sorted = sorted(jobs, key=lambda j: (j["company"].lower(), j["title"].lower()))

    lines = []
    lines.append("# 🛡️ Cybersecurity Summer Internship Tracker\n")
    lines.append(
        "Auto-updating list of **cybersecurity summer internships** pulled "
        "directly from company job boards (Greenhouse, Lever, Ashby, Workday). "
        "Updated automatically by a scheduled GitHub Action.\n"
    )
    lines.append(f"**Last updated:** {now}  |  **Open roles:** {len(jobs_sorted)}\n")
    lines.append(
        "> 🆕 = newly detected since the previous run. "
        "Always confirm details and work-authorization requirements on the "
        "official posting before applying.\n"
    )
    lines.append("| | Company | Role | Location | Apply |")
    lines.append("|---|---|---|---|---|")

    if not jobs_sorted:
        lines.append("| | _No matching roles right now_ | — | — | — |")
    else:
        for j in jobs_sorted:
            flag = "🆕" if j["id"] in new_ids else ""
            title = j["title"].replace("|", "\\|")
            loc = (j["location"] or "").replace("|", "\\|")
            url = j["url"] or ""
            apply = f"[Apply]({url})" if url else "—"
            lines.append(f"| {flag} | {j['company']} | {title} | {loc} | {apply} |")

    lines.append("")
    lines.append("---")
    lines.append(
        "### How this works\n"
        "A scheduled GitHub Action runs `scripts/update.py`, which queries each "
        "company's ATS JSON API, filters for cybersecurity + intern + summer "
        "keywords, diffs against the last run to flag new roles, and rewrites "
        "this file. To add companies, edit **`companies.py`**.\n"
    )
    lines.append(
        "### Add a company\n"
        "Open `companies.py` and append an entry matching the company's ATS "
        "(greenhouse / lever / ashby / workday). See the templates at the "
        "bottom of that file.\n"
    )

    with open(README, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main():
    print(f"Fetching {len(COMPANIES)} companies...")

    all_jobs = []
    for c in COMPANIES:
        got = fetch_company(c)
        # Tag each job with a best-effort sponsorship classification now,
        # while we still know which company config it came from.
        for j in got:
            j["sponsorship"] = classify_sponsorship(j, c)
        print(f"  {c['name']:<24} {len(got):>4} raw postings")
        all_jobs.extend(got)

    # Filter to cyber summer internships.
    matches = [j for j in all_jobs if matches_filters(j)]
    matches_by_id = {j["id"]: j for j in matches}
    print(f"\nMatched {len(matches_by_id)} cybersecurity summer internship(s).")

    # Diff against memory.
    previous = load_previous()
    new_ids = set(matches_by_id) - set(previous)
    gone_ids = set(previous) - set(matches_by_id)

    if new_ids:
        print(f"\n🆕 {len(new_ids)} NEW posting(s):")
        for i in new_ids:
            j = matches_by_id[i]
            print(f"   + [{j['company']}] {j['title']}  ->  {j['url']}")
    else:
        print("\nNo new postings since last run.")

    if gone_ids:
        print(f"\n({len(gone_ids)} previously-listed role(s) no longer match / closed.)")

    # Persist + rebuild README + write the web app's data file.
    write_readme(list(matches_by_id.values()), new_ids)
    save_current(matches_by_id)
    write_web_json(matches_by_id, new_ids)
    print("\nUpdated: README.md, data/listings.json, web/data/jobs.json")


if __name__ == "__main__":
    main()
