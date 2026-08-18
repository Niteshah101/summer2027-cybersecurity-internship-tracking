"""
ats.py  —  one fetcher function per ATS (job-board platform).

Each function takes a company dict from companies.py and returns a list of
normalized job dicts shaped like:

    {
        "id":       "<globally-unique id>",   # ats + native id, so no collisions
        "company":  "CrowdStrike",
        "title":    "Intern - Security Engineer (Summer 2027)",
        "location": "USA - Sunnyvale, CA",
        "url":      "https://.../job/...",
    }

If a company's endpoint errors (wrong token, moved ATS, network blip), the
function prints a warning and returns [] so ONE bad company never crashes the
whole run.
"""

import requests

# A browser-like User-Agent avoids the 403s some boards (esp. Workday) return
# to bare programmatic clients.
HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (cyber-internship-tracker; +https://github.com/)",
}
TIMEOUT = 30


def _get(url, **kwargs):
    """GET helper with shared headers/timeout."""
    return requests.get(url, headers=HEADERS, timeout=TIMEOUT, **kwargs)


# ---------------------------------------------------------------------------
# GREENHOUSE
#   Public API: https://boards-api.greenhouse.io/v1/boards/{token}/jobs
#   Returns {"jobs": [ {id, title, location:{name}, absolute_url}, ... ]}
# ---------------------------------------------------------------------------
def fetch_greenhouse(c):
    token = c["token"]
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
    try:
        r = _get(url)
        r.raise_for_status()
        jobs = r.json().get("jobs", [])
    except Exception as e:
        print(f"  [warn] Greenhouse '{c['name']}' failed: {e}")
        return []

    out = []
    for j in jobs:
        out.append({
            "id": f"greenhouse:{token}:{j.get('id')}",
            "company": c["name"],
            "title": j.get("title", ""),
            "location": (j.get("location") or {}).get("name", ""),
            "url": j.get("absolute_url", ""),
        })
    return out


# ---------------------------------------------------------------------------
# LEVER
#   Public API: https://api.lever.co/v0/postings/{token}?mode=json
#   Returns a flat list of postings [ {id, text, categories:{location}, hostedUrl}, ...]
# ---------------------------------------------------------------------------
def fetch_lever(c):
    token = c["token"]
    url = f"https://api.lever.co/v0/postings/{token}?mode=json"
    try:
        r = _get(url)
        r.raise_for_status()
        jobs = r.json()
    except Exception as e:
        print(f"  [warn] Lever '{c['name']}' failed: {e}")
        return []

    out = []
    for j in jobs:
        cats = j.get("categories", {}) or {}
        out.append({
            "id": f"lever:{token}:{j.get('id')}",
            "company": c["name"],
            "title": j.get("text", ""),
            "location": cats.get("location", ""),
            "url": j.get("hostedUrl", ""),
        })
    return out


# ---------------------------------------------------------------------------
# ASHBY
#   Public API: https://api.ashbyhq.com/posting-api/job-board/{token}
#   Returns {"jobs": [ {id, title, location, jobUrl / applyUrl}, ... ]}
# ---------------------------------------------------------------------------
def fetch_ashby(c):
    token = c["token"]
    url = f"https://api.ashbyhq.com/posting-api/job-board/{token}"
    try:
        r = _get(url)
        r.raise_for_status()
        jobs = r.json().get("jobs", [])
    except Exception as e:
        print(f"  [warn] Ashby '{c['name']}' failed: {e}")
        return []

    out = []
    for j in jobs:
        out.append({
            "id": f"ashby:{token}:{j.get('id')}",
            "company": c["name"],
            "title": j.get("title", ""),
            "location": j.get("location", ""),
            "url": j.get("jobUrl") or j.get("applyUrl", ""),
        })
    return out


# ---------------------------------------------------------------------------
# WORKDAY
#   Hidden JSON API: POST https://{tenant}.{host}/wday/cxs/{tenant}/{site}/jobs
#   Body: {limit, offset, searchText, appliedFacets}. Paginates ~20 at a time.
#   Returns {"total": N, "jobPostings": [ {title, locationsText, externalPath}, ...]}
# ---------------------------------------------------------------------------
def fetch_workday(c):
    tenant, host, site = c["tenant"], c["host"], c["site"]
    endpoint = f"https://{tenant}.{host}/wday/cxs/{tenant}/{site}/jobs"

    out = []
    offset, limit = 0, 20
    # We pre-filter server-side with searchText="intern" to cut download size.
    while True:
        payload = {"limit": limit, "offset": offset,
                   "searchText": "intern", "appliedFacets": {}}
        try:
            r = requests.post(endpoint, json=payload, headers=HEADERS, timeout=TIMEOUT)
            r.raise_for_status()
            data = r.json()
        except Exception as e:
            print(f"  [warn] Workday '{c['name']}' failed: {e}")
            break

        postings = data.get("jobPostings", [])
        total = data.get("total", 0)
        for j in postings:
            path = j.get("externalPath", "")
            out.append({
                "id": f"workday:{tenant}:{path}",
                "company": c["name"],
                "title": j.get("title", ""),
                "location": j.get("locationsText", ""),
                "url": f"https://{tenant}.{host}/en-US/{site}{path}",
            })

        if not postings or (offset + limit) >= total:
            break
        offset += limit
    return out


# ---------------------------------------------------------------------------
# DISPATCHER — maps the "ats" field to the right function.
# ---------------------------------------------------------------------------
FETCHERS = {
    "greenhouse": fetch_greenhouse,
    "lever": fetch_lever,
    "ashby": fetch_ashby,
    "workday": fetch_workday,
}


def fetch_company(c):
    """Route one company dict to its fetcher. Unknown ATS -> warn + skip."""
    fn = FETCHERS.get(c.get("ats"))
    if not fn:
        print(f"  [warn] Unknown ATS for '{c.get('name')}': {c.get('ats')}")
        return []
    return fn(c)
