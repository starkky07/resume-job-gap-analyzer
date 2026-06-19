# Resume vs LinkedIn Job Posting Gap Analysis

## Goal
Given a resume and one or more LinkedIn job posting URLs, identify keyword/skill
gaps and produce concrete, qualitative edits to improve resume-to-posting match
(for ATS keyword scanning and human shortlisting).

## Inputs
- Resume file (PDF). Path provided by user, e.g. `~/Downloads/<name>.pdf`.
- One or more LinkedIn job URLs in the form `https://www.linkedin.com/jobs/view/<id>/`.
  Tracking query params (`?alternateChannel=...&trackingId=...`) are fine, only
  the `/jobs/view/<id>/` path is used.

## Tools (in order)
1. `execution/scrape_linkedin_job.py <url> [url...]`
   - Fetches the **public, logged-out** job posting page (no API key needed).
   - Parses title, company, location, LinkedIn's own criteria block (seniority,
     employment type, job function, industries), and full description text.
   - Saves one JSON per job to `.tmp/jobs/<job_id>.json`.
   - Raises an error if it hits LinkedIn's authwall or can't find the
     description container (markup changed, or posting isn't public).

2. `execution/extract_resume_text.py <resume.pdf>`
   - Extracts plain text via `pdfplumber`, saves to `.tmp/resume.txt`.

3. `execution/gap_analysis.py <resume.txt> <job1.json> [job2.json ...]`
   - Deterministic keyword overlap against a curated skills taxonomy
     (`SKILLS_TAXONOMY` list at the top of the script — extend this list when
     targeting other role types, e.g. add ML/MLOps terms for ML Engineer roles).
   - Outputs `matched_skills`, `missing_skills`, `resume_only_skills`, and a
     `match_rate` per job.
   - This is a **keyword-level signal only**, not the final verdict — Claude
     should read the actual job description + resume and reason about which
     missing keywords are genuinely worth adding (i.e. skills the user
     plausibly has but didn't mention) vs. ones that would be misrepresentation.

## Orchestration step (Claude, not a script)
After running the three scripts:
1. Read the full job description text and the resume text directly.
2. Cross-reference against the `missing_skills` list from `gap_analysis.py`.
3. For each job, write specific, truthful resume edits: which bullet to add a
   keyword to, which existing experience already covers a "missing" skill but
   just isn't phrased with the matching keyword, and which gaps are real
   (skills the user doesn't have and shouldn't fake).
4. Never invent experience. Only suggest rewording/resurfacing skills the user
   actually has, or flag genuine gaps as things to address before applying
   (a course, a side project, etc).

## Environment
- Project venv at `.venv/` has `requests`, `beautifulsoup4`, `pdfplumber` installed.
  Run scripts with `.venv/bin/python execution/<script>.py ...`.

## Known limitations / edge cases
- LinkedIn job pages are scraped via their public, logged-out HTML view. If
  LinkedIn changes this markup or starts authwalling these URLs, the scraper
  will fail loudly (`RuntimeError`) rather than silently returning garbage —
  if that happens, re-inspect the HTML (`curl -A "<chrome UA>" <url>`) and
  update the CSS selectors in `scrape_linkedin_job.py`.
- Some postings (especially smaller companies, or "easy apply" only) may not
  expose the full description publicly — same authwall failure mode applies.
- The skills taxonomy is hand-curated and data-engineering-focused. For other
  role types, extend `SKILLS_TAXONOMY` in `execution/gap_analysis.py` first.
- We deliberately did NOT use a paid scraping API (e.g. ScrapeCreators) for
  job postings — LinkedIn job pages are public and directly fetchable, so a
  free `requests`-based scrape is sufficient and avoids per-request cost.
  (ScrapeCreators *was* considered for LinkedIn profile scraping, but their
  profile endpoint doesn't return work history/job titles publicly anymore,
  so it was dropped in favor of this job-posting-based approach.)
