# -*- coding: utf-8 -*-
"""
Production-grade bulk ATS resume generator (DOCX + optional PDF).
Fixes fake.university(), role filename sanitization, date realism,
and batch PDF conversion.
"""

import argparse
import os
import random
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from faker import Faker

INDUSTRIES = ["IT", "Finance", "Healthcare", "E-commerce", "Education", "Manufacturing", "SaaS", "FinTech"]
DEGREES = ["B.Sc", "B.Tech", "M.Sc", "MCA", "MBA", "B.E."]
MAJORS = ["Computer Science", "Information Technology", "Data Science", "Business Administration", "Software Engineering", "Electronics"]
UNIVERSITIES = [
    "National Institute of Technology",
    "Indian Institute of Technology",
    "Massachusetts Institute of Technology",
    "University of California, Berkeley",
    "Stanford University",
    "Georgia Institute of Technology",
    "University of Pune",
    "Delhi Technological University",
]
ACTION_VERBS = [
    "Engineered", "Architected", "Automated", "Optimized", "Led",
    "Implemented", "Scaled", "Streamlined", "Designed", "Spearheaded",
]


def sanitize_filename(name: str) -> str:
    """Remove characters invalid on Windows/Linux filesystems."""
    return re.sub(r'[\\/*?:"<>|\s]+', "_", str(name).strip()).strip("_")


def load_job_data(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Missing '{csv_path}'. Expected CSV format:\n"
            "Role,Keyword1,Keyword2,Keyword3,Keyword4,Keyword5"
        )
    df = pd.read_csv(csv_path)
    if "Role" not in df.columns or df.empty:
        raise ValueError("CSV must contain a non-empty 'Role' column.")
    return df


def generate_experience(fake: Faker, role: str, keywords: list[str], num_jobs: int) -> list[dict]:
    experiences = []
    end_year = datetime.now().year

    for i in range(num_jobs):
        duration_years = random.randint(1, 3)
        start_year = end_year - duration_years
        date_range = f"{start_year} – {'Present' if i == 0 else end_year}"
        end_year = start_year

        company = fake.company()
        industry = random.choice(INDUSTRIES)
        k_sample = random.sample(keywords, min(3, len(keywords))) if keywords else ["cross-functional tools"]

        bullets = [
            f"{random.choice(ACTION_VERBS)} {k_sample[0]} workflows in the {industry} sector, improving delivery efficiency by {random.randint(15, 45)}%.",
            f"Collaborated with stakeholders to deploy {', '.join(k_sample)}, reducing manual overhead by {random.randint(5, 18)} hours per week.",
            f"Maintained documentation, QA checks, and KPI reporting aligned with quarterly {role} targets.",
        ]

        experiences.append({
            "title": role,
            "company": company,
            "date_range": date_range,
            "bullets": bullets,
        })
    return experiences


def add_section_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run(text.upper())
    run.bold = True
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor(30, 58, 138)


def create_resume(fake: Faker, out_path: Path, role: str, keywords: list[str]) -> None:
    doc = Document()

    # Clean 0.6 in margins for ATS-friendly layout
    for section in doc.sections:
        section.top_margin = Inches(0.6)
        section.bottom_margin = Inches(0.6)
        section.left_margin = Inches(0.65)
        section.right_margin = Inches(0.65)

    # Header: Name & Contact
    name_p = doc.add_paragraph()
    name_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name_run = name_p.add_run(fake.name())
    name_run.bold = True
    name_run.font.size = Pt(18)

    contact_p = doc.add_paragraph()
    contact_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact_line = f"{fake.email()} | {fake.phone_number()} | {fake.city()}, {fake.country_code()}"
    c_run = contact_p.add_run(contact_line)
    c_run.font.size = Pt(9.5)
    c_run.font.color.rgb = RGBColor(71, 85, 105)

    # Professional Summary
    add_section_heading(doc, "Professional Summary")
    top_skills = ", ".join(random.sample(keywords, min(4, len(keywords)))) if keywords else role
    summary = doc.add_paragraph(
        f"Results-driven {role} with hands-on experience delivering scalable solutions across "
        f"{top_skills}. Proven track record of improving operational reliability and meeting strict deadlines."
    )
    summary.paragraph_format.space_after = Pt(4)

    # Skills
    add_section_heading(doc, "Core Skills")
    skills_str = " • ".join(keywords) if keywords else "Problem Solving • System Design • Communication"
    doc.add_paragraph(skills_str)

    # Experience
    add_section_heading(doc, "Professional Experience")
    for exp in generate_experience(fake, role, keywords, random.randint(2, 3)):
        header_p = doc.add_paragraph()
        header_p.paragraph_format.space_before = Pt(4)
        header_p.paragraph_format.space_after = Pt(1)
        r_title = header_p.add_run(f"{exp['title']} — {exp['company']} ")
        r_title.bold = True
        r_title.font.size = Pt(10.5)
        r_date = header_p.add_run(f"({exp['date_range']})")
        r_date.italic = True
        r_date.font.size = Pt(9.5)

        for b in exp["bullets"]:
            bp = doc.add_paragraph(b, style="List Bullet")
            bp.paragraph_format.space_after = Pt(1.5)

    # Education
    add_section_heading(doc, "Education")
    grad_year = datetime.now().year - random.randint(2, 10)
    doc.add_paragraph(
        f"{random.choice(DEGREES)} in {random.choice(MAJORS)} — "
        f"{random.choice(UNIVERSITIES)} ({grad_year})"
    )

    doc.save(str(out_path))


def convert_batch_to_pdf(output_dir: Path) -> None:
    try:
        from docx2pdf import convert
    except ImportError:
        print("Skipping PDF conversion: 'docx2pdf' is not installed.")
        return

    print("Converting DOCX files to PDF in a single batch...")
    convert(str(output_dir))


def main() -> None:
    parser = argparse.ArgumentParser(description="Bulk ATS Resume Generator")
    parser.add_argument("--csv", default="job_roles_keywords.csv", help="Input CSV path")
    parser.add_argument("--out", default="ATS_Resumes", help="Output directory")
    parser.add_argument("--count", type=int, default=100, help="Number of resumes to generate")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument("--pdf", action="store_true", help="Batch-convert generated DOCX files to PDF")
    args = parser.parse_args()

    random.seed(args.seed)
    Faker.seed(args.seed)
    fake = Faker()

    output_dir = Path(args.out)
    output_dir.mkdir(parents=True, exist_ok=True)

    job_data = load_job_data(Path(args.csv))

    for i in range(1, args.count + 1):
        row = job_data.sample(n=1).iloc[0]
        role = str(row["Role"]).strip()
        keywords = [
            str(row[col]).strip()
            for col in job_data.columns
            if col != "Role" and pd.notna(row[col]) and str(row[col]).strip()
        ]
        safe_role = sanitize_filename(role)
        out_path = output_dir / f"Resume_{i:03d}_{safe_role}.docx"
        create_resume(fake, out_path, role, keywords)

    print(f"Generated {args.count} ATS-friendly DOCX resumes in '{output_dir}'.")

    if args.pdf:
        convert_batch_to_pdf(output_dir)
        print("PDF batch conversion finished.")


if __name__ == "__main__":
    main()
