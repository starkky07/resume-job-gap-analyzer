#!/usr/bin/env python3
"""Scrape a public LinkedIn job posting (logged-out view) into structured JSON.

Usage:
    .venv/bin/python execution/scrape_linkedin_job.py <job_url> [more_urls...]

Writes one JSON file per job to .tmp/jobs/<job_id>.json and also prints
the combined list to stdout.
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
}

TMP_DIR = Path(__file__).resolve().parent.parent / ".tmp" / "jobs"


def job_id_from_url(url: str) -> str:
    match = re.search(r"/jobs/view/(\d+)", url)
    if match:
        return match.group(1)
    return re.sub(r"[^a-zA-Z0-9]+", "_", urlparse(url).path).strip("_")


def clean_text(soup_node) -> str:
    text = soup_node.get_text(separator="\n")
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def scrape_job(url: str) -> dict:
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    if "authwall" in resp.url or "Join LinkedIn" in resp.text[:2000]:
        raise RuntimeError(f"Hit LinkedIn authwall for {url} - posting may not be public")

    soup = BeautifulSoup(resp.text, "html.parser")

    title_tag = soup.find("title")
    page_title = title_tag.get_text().replace(" | LinkedIn", "").strip() if title_tag else ""

    job_title_tag = soup.select_one("h1")
    job_title = job_title_tag.get_text(strip=True) if job_title_tag else page_title

    company_tag = soup.select_one("a.topcard__org-name-link, span.topcard__flavor")
    company = company_tag.get_text(strip=True) if company_tag else None

    location_tag = soup.select_one("span.topcard__flavor--bullet")
    location = location_tag.get_text(strip=True) if location_tag else None

    description_tag = soup.select_one("div.show-more-less-html__markup")
    description = clean_text(description_tag) if description_tag else None

    criteria = {}
    for item in soup.select("li.description__job-criteria-item"):
        header = item.select_one(".description__job-criteria-subheader")
        value = item.select_one(".description__job-criteria-text")
        if header and value:
            criteria[header.get_text(strip=True)] = value.get_text(strip=True)

    if not description:
        raise RuntimeError(
            f"Could not find job description on page for {url} - "
            "LinkedIn markup may have changed, or this posting requires login"
        )

    return {
        "url": url,
        "job_id": job_id_from_url(url),
        "title": job_title,
        "company": company,
        "location": location,
        "criteria": criteria,
        "description": description,
    }


def main(urls: list[str]) -> None:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for url in urls:
        try:
            job = scrape_job(url)
        except Exception as exc:
            print(f"FAILED: {url} -> {exc}", file=sys.stderr)
            continue
        out_path = TMP_DIR / f"{job['job_id']}.json"
        out_path.write_text(json.dumps(job, indent=2))
        print(f"Saved {out_path}")
        results.append(job)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: scrape_linkedin_job.py <job_url> [more_urls...]", file=sys.stderr)
        sys.exit(1)
    main(sys.argv[1:])
