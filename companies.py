# =============================================================================
#  companies.py  —  THE ONLY FILE YOU NEED TO EDIT TO ADD MORE COMPANIES
# =============================================================================
#
#  Each entry describes ONE company and which ATS (job-board platform) it uses.
#  The fetcher reads this list, calls the right API for each, and merges results.
#
#  HOW TO ADD A COMPANY  ------------------------------------------------------
#  1. Figure out which ATS the company uses (look at their careers-page URL):
#
#       greenhouse -> boards.greenhouse.io/COMPANY   OR   COMPANY on greenhouse
#       lever      -> jobs.lever.co/COMPANY
#       ashby      -> jobs.ashbyhq.com/COMPANY
#       workday    -> COMPANY.wdN.myworkdayjobs.com/en-US/SITE
#
#  2. Copy one of the example dicts below and fill in the fields.
#  3. Commit. The next scheduled run picks it up automatically.
#
#  Field reference per ATS:
#    greenhouse : {"name","ats":"greenhouse","token": <board-token>}
#    lever      : {"name","ats":"lever","token": <company-slug>}
#    ashby      : {"name","ats":"ashby","token": <company-slug>}
#    workday    : {"name","ats":"workday","tenant","host","site"}
#
#  NOTE: The tokens/slugs below are common guesses. Some may be wrong or the
#  company may have moved ATS — VERIFY each against the live careers URL. Any
#  that 404 will simply be skipped and logged, so a wrong entry won't break
#  the whole run.
# =============================================================================

COMPANIES = [
    # ---- WORKDAY examples ----------------------------------------------------
    {
        "name": "CrowdStrike",
        "ats": "workday",
        "tenant": "crowdstrike",
        "host": "wd5.myworkdayjobs.com",
        "site": "crowdstrikecareers",
    },
    {
        "name": "Palo Alto Networks",
        "ats": "workday",
        "tenant": "paloaltonetworks",
        "host": "wd3.myworkdayjobs.com",
        "site": "PaloAltoNetworks",
    },
    {
        "name": "Salesforce",
        "ats": "workday",
        "tenant": "salesforce",
        "host": "wd12.myworkdayjobs.com",
        "site": "External_Career_Site",
    },

    # ---- GREENHOUSE examples -------------------------------------------------
    {
        "name": "Okta",
        "ats": "greenhouse",
        "token": "okta",
    },
    {
        "name": "Databricks",
        "ats": "greenhouse",
        "token": "databricks",
    },

    # ---- LEVER examples ------------------------------------------------------
    {
        "name": "Netflix",
        "ats": "lever",
        "token": "netflix",
    },

    # ---- ASHBY examples ------------------------------------------------------
    {
        "name": "Ramp",
        "ats": "ashby",
        "token": "ramp",
    },

    # -------------------------------------------------------------------------
    #  ADD MORE COMPANIES BELOW THIS LINE
    #  (copy a matching template above, change the name + token/tenant)
    # -------------------------------------------------------------------------

    # {"name": "", "ats": "greenhouse", "token": ""},
    # {"name": "", "ats": "lever", "token": ""},
    # {"name": "", "ats": "ashby", "token": ""},
    # {"name": "", "ats": "workday", "tenant": "", "host": "wd5.myworkdayjobs.com", "site": ""},
]


# =============================================================================
#  KEYWORD FILTERS — tune what counts as a "cybersecurity summer internship"
# =============================================================================

# Title/description must contain at least one of these to count as an INTERNSHIP.
INTERN_KEYWORDS = [
    "intern", "internship", "co-op", "coop", "summer analyst",
    "university program", "student program",
]

# ...AND at least one of these to count as CYBERSECURITY-related.
SECURITY_KEYWORDS = [
    "security", "cyber", "cybersecurity", "infosec", "soc analyst",
    "soc ", "threat", "malware", "detection", "vulnerability", "appsec",
    "application security", "incident response", "red team", "blue team",
    "offensive security", "penetration", "pentest", "forensics",
    "security engineer", "security analyst", "threat intelligence",
]

# ...AND (optionally) at least one of these to count as SUMMER / right cycle.
# Set SUMMER_KEYWORDS = [] to disable the season filter entirely.
SUMMER_KEYWORDS = [
    "summer", "2027",
]

# -----------------------------------------------------------------------------
#  SPONSORSHIP DETECTION (best-effort)
#
#  ATS APIs rarely expose visa-sponsorship status in a structured field, so we
#  guess from the job TITLE/LOCATION text we have. Anything we can't classify is
#  marked "unknown" (shown as a yellow "sponsorship?" badge in the web app).
#
#  If a title/text contains any NO_SPONSORSHIP phrase -> "none".
#  Else if it contains any WILL_SPONSOR phrase        -> "sponsors".
#  Else                                               -> "unknown".
#
#  You can also HARD-CODE a company's status in companies.py by adding
#  "sponsorship": "none" | "sponsors" to that company's dict — that overrides
#  the keyword guess for every one of its roles.
# -----------------------------------------------------------------------------
NO_SPONSORSHIP_PHRASES = [
    "no sponsorship", "not sponsor", "cannot sponsor", "unable to sponsor",
    "will not sponsor", "without sponsorship", "no visa", "us citizen",
    "u.s. citizen", "citizenship required", "must be authorized to work",
    "security clearance", "active clearance",
]
WILL_SPONSOR_PHRASES = [
    "visa sponsorship available", "will sponsor", "sponsorship available",
    "cpt", "opt", "f-1", "sponsor eligible candidates",
]
