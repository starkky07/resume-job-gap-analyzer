#!/usr/bin/env python3
"""Keyword-overlap gap analysis between a resume and job posting(s).

Usage:
    .venv/bin/python execution/gap_analysis.py <resume.txt> <job1.json> [job2.json ...]

For each job, reports which taxonomy skills appear in the job description but
NOT in the resume (gaps), and which appear in both (matches). Skills are
canonicalized through a synonym map (e.g. "pyspark" and "spark-sql" both roll
up to "spark"), and gaps are weighted by whether they appear in the posting's
"required" section vs a "preferred/nice-to-have" section.

This is still a keyword-level pass, not a final verdict - Claude should read
the actual text and use this as raw signal, not gospel.
"""
import json
import re
import sys
from pathlib import Path

# Curated, extensible skill taxonomy: canonical name -> variant spellings/synonyms.
# Add entries here as you target other role types. Patterns are matched with
# word boundaries, case-insensitive, against both resume and job text.
SKILLS_TAXONOMY: dict[str, list[str]] = {
    "python": ["python"],
    "sql": ["sql"],
    "nosql": ["nosql", "no-sql"],
    "scala": ["scala"],
    "java": ["java"],
    "c++": ["c\\+\\+"],
    "spark": ["spark", "apache spark", "pyspark", "spark-sql", "sparksql"],
    "hadoop": ["hadoop"],
    "hive": ["hive"],
    "sqoop": ["sqoop"],
    "kafka": ["kafka"],
    "airflow": ["airflow", "apache airflow"],
    "databricks": ["databricks"],
    "delta lake": ["delta lake"],
    "unity catalog": ["unity catalog"],
    "aws": ["aws", "amazon web services"],
    "azure": ["azure"],
    "gcp": ["gcp", "google cloud"],
    "redshift": ["redshift"],
    "glue": ["glue", "aws glue"],
    "athena": ["athena"],
    "emr": ["emr"],
    "kinesis": ["kinesis"],
    "lambda": ["lambda", "aws lambda"],
    "s3": ["s3"],
    "iam": ["iam"],
    "cloudwatch": ["cloudwatch"],
    "sagemaker": ["sagemaker"],
    "snowflake": ["snowflake"],
    "cassandra": ["cassandra"],
    "mongodb": ["mongodb", "mongo"],
    "hbase": ["hbase"],
    "etl": ["etl"],
    "elt": ["elt"],
    "data warehouse": ["data warehouse", "data warehousing"],
    "data lake": ["data lake"],
    "data pipeline": ["data pipeline", "data pipelines"],
    "streaming": ["streaming", "stream processing", "real-time", "real time"],
    "batch processing": ["batch processing", "batch pipeline"],
    "docker": ["docker", "containerization"],
    "kubernetes": ["kubernetes", "k8s"],
    "terraform": ["terraform"],
    "ci/cd": ["ci/cd", "cicd", "continuous integration", "continuous deployment"],
    "git": ["git", "github", "gitlab", "version control"],
    "machine learning": ["machine learning", "ml(?!s)"],
    "tableau": ["tableau"],
    "power bi": ["power bi", "powerbi"],
    "excel": ["excel"],
    "agile": ["agile"],
    "scrum": ["scrum"],
    "data quality": ["data quality"],
    "data governance": ["data governance"],
}

# Heading lines that typically introduce a "nice to have" section in a job
# posting (e.g. a standalone "PLUSES" or "Preferred Qualifications:" line).
# Matched against a whole line, not a substring, so phrases like
# "(Azure preferred)" inside a requirements bullet don't false-trigger a split.
PREFERRED_SECTION_HEADING = re.compile(
    r"^\s*(preferred(\s+qualifications)?|nice[- ]to[- ]have|desirable(\s+skills)?"
    r"|pluses?|bonus(\s+points)?|good\s+to\s+have)\s*:?\s*$",
    re.IGNORECASE,
)


def find_skills(text: str) -> set[str]:
    """Return the set of canonical skill names present in text."""
    text_lower = text.lower()
    found = set()
    for canonical, variants in SKILLS_TAXONOMY.items():
        for variant in variants:
            if re.search(r"\b" + variant + r"\b", text_lower):
                found.add(canonical)
                break
    return found


def split_required_preferred(description: str) -> tuple[str, str]:
    """Split a job description into (required_text, preferred_text) using the
    first standalone preferred/nice-to-have heading LINE as the split point
    (not a substring match, to avoid false triggers like "(Azure preferred)"
    inside a requirements bullet). If no heading line is found, the whole
    text counts as required."""
    lines = description.split("\n")
    for i, line in enumerate(lines):
        if PREFERRED_SECTION_HEADING.match(line):
            return "\n".join(lines[:i]), "\n".join(lines[i:])
    return description, ""


def analyze(resume_text: str, job: dict) -> dict:
    description = job.get("description", "")
    title = job.get("title", "")
    required_text, preferred_text = split_required_preferred(description)
    required_text = f"{title}\n{required_text}"

    resume_skills = find_skills(resume_text)
    required_skills = find_skills(required_text)
    preferred_skills = find_skills(preferred_text) - required_skills

    matched_required = sorted(resume_skills & required_skills)
    missing_required = sorted(required_skills - resume_skills)
    matched_preferred = sorted(resume_skills & preferred_skills)
    missing_preferred = sorted(preferred_skills - resume_skills)
    resume_only = sorted(resume_skills - required_skills - preferred_skills)

    # Required matches weighted 2x, preferred matches weighted 1x.
    weighted_total = len(required_skills) * 2 + len(preferred_skills)
    weighted_matched = len(matched_required) * 2 + len(matched_preferred)
    match_rate = round(weighted_matched / weighted_total * 100, 1) if weighted_total else None

    return {
        "job_title": title,
        "company": job.get("company"),
        "url": job.get("url"),
        "matched_required_skills": matched_required,
        "missing_required_skills": missing_required,
        "matched_preferred_skills": matched_preferred,
        "missing_preferred_skills": missing_preferred,
        "resume_only_skills": resume_only,
        "weighted_match_rate": match_rate,
    }


def main(resume_path: str, job_paths: list[str]) -> None:
    resume_text = Path(resume_path).read_text()
    reports = []
    for job_path in job_paths:
        job = json.loads(Path(job_path).read_text())
        reports.append(analyze(resume_text, job))
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: gap_analysis.py <resume.txt> <job1.json> [job2.json ...]", file=sys.stderr)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2:])
