"""Streamlit app: Resume vs LinkedIn Job Posting gap analyzer.

Run locally:    streamlit run app.py
Deployed on Streamlit Community Cloud, this is the app entry point.
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "execution"))

from extract_resume_text import extract_text  # noqa: E402
from gap_analysis import analyze  # noqa: E402
from scrape_linkedin_job import scrape_job  # noqa: E402

st.set_page_config(page_title="Resume vs LinkedIn Job Gap Analyzer", page_icon="🧩")
st.title("Resume vs LinkedIn Job Gap Analyzer")
st.caption(
    "Upload your resume and paste public LinkedIn job posting links. "
    "Get a keyword-level gap report: what matches, what's missing, "
    "split by required vs preferred skills."
)

resume_file = st.file_uploader("Resume (PDF)", type=["pdf"])
job_urls_raw = st.text_area(
    "LinkedIn job URLs (one per line)",
    height=120,
    placeholder="https://www.linkedin.com/jobs/view/1234567890/",
)

if st.button("Analyze", type="primary"):
    if not resume_file or not job_urls_raw.strip():
        st.warning("Upload a resume and add at least one job URL.")
    else:
        with st.spinner("Reading resume..."):
            resume_text = extract_text(resume_file)

        urls = [u.strip() for u in job_urls_raw.splitlines() if u.strip()]
        for url in urls:
            st.divider()
            try:
                with st.spinner(f"Scraping {url}..."):
                    job = scrape_job(url)
            except Exception as exc:
                st.error(f"Could not scrape {url}: {exc}")
                continue

            report = analyze(resume_text, job)
            st.subheader(f"{report['job_title']} — {report['company']}")
            if report["weighted_match_rate"] is not None:
                st.metric("Weighted match rate", f"{report['weighted_match_rate']}%")

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**✅ Matched — required**")
                st.write(", ".join(report["matched_required_skills"]) or "—")
                st.markdown("**✅ Matched — preferred**")
                st.write(", ".join(report["matched_preferred_skills"]) or "—")
            with col2:
                st.markdown("**❌ Missing — required (biggest gaps)**")
                st.write(", ".join(report["missing_required_skills"]) or "—")
                st.markdown("**❌ Missing — preferred**")
                st.write(", ".join(report["missing_preferred_skills"]) or "—")

            st.markdown("**On your resume, not in this posting**")
            st.write(", ".join(report["resume_only_skills"]) or "—")

st.divider()
st.caption(
    "This is a keyword-level signal only, not a final verdict — read the actual "
    "job description before editing your resume. Your resume is processed in "
    "memory for this session only and is not stored."
)
