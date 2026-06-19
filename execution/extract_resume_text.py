#!/usr/bin/env python3
"""Extract plain text from a resume PDF.

Usage:
    .venv/bin/python execution/extract_resume_text.py <resume.pdf>

Writes the extracted text to .tmp/resume.txt and prints it to stdout.
"""
import sys
from pathlib import Path

import pdfplumber

TMP_DIR = Path(__file__).resolve().parent.parent / ".tmp"


def extract_text(pdf_path: str) -> str:
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text() or "")
    return "\n".join(pages)


def main(pdf_path: str) -> None:
    text = extract_text(pdf_path)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    out_path = TMP_DIR / "resume.txt"
    out_path.write_text(text)
    print(f"Saved {out_path}\n")
    print(text)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: extract_resume_text.py <resume.pdf>", file=sys.stderr)
        sys.exit(1)
    main(sys.argv[1])
