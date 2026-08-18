# 🛡️ Cybersecurity Summer Internship Tracker

An auto-updating tracker for **cybersecurity summer internships**, pulled
directly from company job boards (Greenhouse, Lever, Ashby, Workday) and
refreshed automatically by a scheduled GitHub Action.

> This file is rewritten automatically once the Action runs. Until the first
> run, you're seeing the setup instructions below. After that, this section is
> replaced by a live table of open roles, with 🆕 marking newly-detected ones.

---

## How it works

```
GitHub Actions (cron: every 6 hours)
        │  triggers
        ▼
scripts/update.py
   1. Fetch each company's jobs via its ATS JSON API   (scripts/ats.py)
   2. Filter to cybersecurity + intern + summer roles  (keywords in companies.py)
   3. Diff against data/listings.json to find NEW roles
   4. Rewrite README.md   +   save data/listings.json
        │
        ▼
Commits the changes back to the repo (that's the "update")
```

The saved `data/listings.json` is the tracker's **memory** — it's how the
script tells a brand-new posting from one it already listed.

## Setup (one time)

1. **Create a new GitHub repo** and push these files to it.
2. Go to **Settings → Actions → General → Workflow permissions** and select
   **"Read and write permissions"** (so the Action can commit updates).
3. Go to the **Actions** tab, enable workflows, and click **Run workflow** on
   "Update Internship Tracker" to do the first run immediately (otherwise it
   waits for the next scheduled slot).
4. That's it — it now runs every 6 hours on its own.

## Add or remove companies

Edit **`companies.py`** — it's the only file you need to touch. Each company is
one dict keyed by its ATS:

```python
{"name": "Okta",              "ats": "greenhouse", "token": "okta"}
{"name": "Netflix",           "ats": "lever",      "token": "netflix"}
{"name": "Ramp",              "ats": "ashby",      "token": "ramp"}
{"name": "CrowdStrike",       "ats": "workday",
 "tenant": "crowdstrike", "host": "wd5.myworkdayjobs.com", "site": "crowdstrikecareers"}
```

**Finding the right value** — look at the company's public careers URL:

| ATS | Careers URL looks like | What to put |
|---|---|---|
| Greenhouse | `boards.greenhouse.io/okta` | `token` = `okta` |
| Lever | `jobs.lever.co/netflix` | `token` = `netflix` |
| Ashby | `jobs.ashbyhq.com/ramp` | `token` = `ramp` |
| Workday | `crowdstrike.wd5.myworkdayjobs.com/en-US/crowdstrikecareers` | `tenant`=`crowdstrike`, `host`=`wd5.myworkdayjobs.com`, `site`=`crowdstrikecareers` |

A wrong/moved entry just gets skipped and logged — it won't break the run.

## Tune what counts as a match

Also in `companies.py`:

- `INTERN_KEYWORDS`  — must contain one (intern, co-op, summer analyst, …)
- `SECURITY_KEYWORDS` — must contain one (security, cyber, SOC, threat, pentest, …)
- `SUMMER_KEYWORDS` — must contain one (summer, 2027). Set to `[]` to disable
  the season filter and see every cyber internship regardless of term.

## The web app

`web/index.html` is a light, single-file board that reads `web/data/jobs.json`
(written by the same Action) and gives you search, a company filter, and a
**"hide no-sponsorship"** toggle. Each role shows a status badge:

- 🟢 **sponsors** — text indicated sponsorship / CPT / OPT is available
- 🔴 **no sponsorship** — text indicated citizenship/clearance required, or a
  company you hard-coded as non-sponsoring
- 🟡 **sponsorship ?** — unknown (the default; ATS APIs rarely state this)

**Why it reads a file instead of fetching live:** browsers can't call
Greenhouse/Lever/Workday directly — those APIs block cross-origin (CORS)
requests. The Action fetches server-side and writes `jobs.json`; the page reads
it. Every refresh re-reads the file (cache-busted), so you always see the latest
the Action collected.

**Host it free on GitHub Pages:** Settings → Pages → deploy from branch, then
open `/web/index.html`. Or just open the file locally after a run.

**Setting sponsorship status:** it's auto-guessed from posting text via the
`NO_SPONSORSHIP_PHRASES` / `WILL_SPONSOR_PHRASES` lists in `companies.py`. To be
certain for a company, hard-code it in that company's dict:
`{"name": "Acme", "ats": "greenhouse", "token": "acme", "sponsorship": "none"}`.

## Run locally (to test before pushing)

```bash
pip install -r requirements.txt
python scripts/update.py           # writes README, data/, and web/data/jobs.json
# then open web/index.html in a browser (or serve the web/ folder)
python -m http.server -d web 8000  # http://localhost:8000
```

## Notes & limitations

- Workday sometimes returns `403` to programmatic requests; the browser-like
  `User-Agent` in `scripts/ats.py` usually prevents this, but a few tenants are
  stricter.
- The filter matches on **title + location** text. Some boards hide the year in
  the description (which this doesn't fetch), so if a company buries "Summer
  2027" only in the body, loosen `SUMMER_KEYWORDS` or set it to `[]`.
- Always confirm role details and **work-authorization / sponsorship**
  requirements on the official posting before applying.

## Optional: Discord / email alerts

The script already prints new roles to the Action log. To get pushed
notifications, add a step that POSTs `new_ids` to a Discord/Slack webhook, or
use a marketplace Action to email the run summary. (Left out by default to keep
setup zero-config.)
