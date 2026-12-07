"""Public Resume Builder, Keyword Checker, and ATS PDF Generator (/api/resume/*)."""
import io
import re
from xml.sax.saxutils import escape

from flask import Blueprint, jsonify, request, send_file
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

import db
from security import bad, text

bp = Blueprint("resume", __name__, url_prefix="/api/resume")

ROLE_KEYWORDS = {
    "Full Stack Developer": [
        "react", "javascript", "typescript", "html", "css", "python", "node",
        "rest api", "sql", "postgresql", "git", "github", "docker", "testing", "deployment",
    ],
    "Frontend Developer": [
        "react", "javascript", "typescript", "html", "css", "tailwind", "responsive",
        "vite", "redux", "rest api", "accessibility", "git", "github", "testing", "ui",
    ],
    "Backend Developer (Python)": [
        "python", "flask", "django", "fastapi", "sql", "postgresql", "rest api",
        "authentication", "jwt", "pytest", "git", "github", "docker", "linux", "caching",
    ],
    "Data Analyst": [
        "sql", "python", "excel", "power bi", "tableau", "pandas", "numpy",
        "data cleaning", "statistics", "dashboard", "visualization", "etl", "reporting", "kpi",
    ],
    "UI/UX Designer": [
        "figma", "wireframe", "prototype", "user research", "usability", "design system",
        "typography", "accessibility", "responsive", "user flow", "case study", "ui", "ux",
    ],
    "Digital Marketing": [
        "seo", "sem", "google analytics", "social media", "content marketing", "copywriting",
        "email marketing", "meta ads", "google ads", "conversion", "funnel", "campaign", "kpi",
    ],
    "HR & Operations": [
        "recruitment", "screening", "onboarding", "interview", "communication", "excel",
        "coordination", "scheduling", "policy", "documentation", "operations", "hris", "analytics",
    ],
    "Software Engineer Intern": [
        "python", "java", "javascript", "data structures", "algorithms", "oop",
        "sql", "git", "github", "rest api", "debugging", "testing", "problem solving",
    ],
}

DEFAULT_KEYWORDS = ROLE_KEYWORDS["Full Stack Developer"]

ACTION_VERBS = ("built", "developed", "designed", "implemented", "created", "launched", "automated", "improved", "led", "analyzed")


def _keywords_for_role(role_title):
    if role_title in ROLE_KEYWORDS:
        return ROLE_KEYWORDS[role_title]
    low = (role_title or "").lower()
    if "front" in low or "react" in low:
        return ROLE_KEYWORDS["Frontend Developer"]
    if "python" in low or "back" in low:
        return ROLE_KEYWORDS["Backend Developer (Python)"]
    if "data" in low or "analy" in low:
        return ROLE_KEYWORDS["Data Analyst"]
    if "ui" in low or "ux" in low or "design" in low:
        return ROLE_KEYWORDS["UI/UX Designer"]
    if "market" in low or "growth" in low:
        return ROLE_KEYWORDS["Digital Marketing"]
    if "hr" in low or "operat" in low:
        return ROLE_KEYWORDS["HR & Operations"]
    return DEFAULT_KEYWORDS


def _site_roles():
    try:
        rows = db.q("select title, track from open_roles where active order by track, title") or []
    except Exception:
        rows = []
    titles = [r["title"] for r in rows] if rows else list(ROLE_KEYWORDS.keys())
    return [{"title": t, "keywords": _keywords_for_role(t)} for t in titles]


def _extract_pdf_text(file_storage):
    raw = file_storage.read(3 * 1024 * 1024 + 1)
    if len(raw) > 3 * 1024 * 1024:
        bad("Please upload a file smaller than 3 MB.")
    name = (file_storage.filename or "").lower()
    if name.endswith(".txt") or name.endswith(".md"):
        return raw.decode("utf-8", "ignore")
    if name.endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(raw))
            return "\n".join((p.extract_text() or "") for p in reader.pages[:10]).strip()
        except Exception:
            bad("Could not read text from this PDF. Try pasting your resume text or using the builder.")
    bad("Please upload a PDF or TXT resume file, or paste your resume text.")


def _combine_builder_text(data):
    parts = [
        data.get("name", ""),
        data.get("email", ""),
        data.get("phone", ""),
        data.get("location", ""),
        data.get("linkedin", ""),
        data.get("github", ""),
        data.get("role", ""),
        data.get("summary", ""),
        data.get("skills", ""),
        data.get("projects", ""),
        data.get("experience", ""),
        data.get("education", ""),
        data.get("certifications", ""),
    ]
    return "\n".join(str(p or "") for p in parts if p).strip()


def analyze_resume(role, raw_text):
    keywords = _keywords_for_role(role)
    low = (raw_text or "").lower()
    matched = [kw for kw in keywords if re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", low)]
    missing = [kw for kw in keywords if kw not in matched]

    has_email = bool(re.search(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", low))
    has_phone = bool(re.search(r"\d{8,}", re.sub(r"[\s\-()+]", "", low)))
    has_links = ("github.com" in low or "linkedin.com" in low or "http" in low)
    has_projects = ("project" in low or any(v in low for v in ACTION_VERBS))
    has_education = any(w in low for w in ("b.tech", "btech", "b.e", "bca", "mca", "b.sc", "bsc", "college", "university", "degree", "education"))
    word_count = len(re.findall(r"\S+", raw_text or ""))

    checks = [
        {"label": "Contact info (email & phone)", "ok": has_email and has_phone},
        {"label": "GitHub / LinkedIn / portfolio link", "ok": has_links},
        {"label": "Projects & action verbs", "ok": has_projects},
        {"label": "Education details", "ok": has_education},
        {"label": "Good length (120+ words)", "ok": word_count >= 120},
    ]

    kw_score = (len(matched) / len(keywords)) * 70 if keywords else 0
    sec_score = (sum(1 for c in checks if c["ok"]) / len(checks)) * 30
    score = min(100, round(kw_score + sec_score))

    tips = []
    if missing:
        tips.append(f"Add relevant {role} keywords you actually know: {', '.join(missing[:6])}.")
    if not has_links:
        tips.append("Include your GitHub or LinkedIn URL so reviewers can inspect your code and profile.")
    if not has_projects:
        tips.append("Describe 2–3 projects using action verbs (Built, Implemented, Deployed) and measurable outcomes.")
    if word_count < 120:
        tips.append("Expand your project bullets and skills summary so your resume gives enough context (aim for 150–450 words).")
    if not (has_email and has_phone):
        tips.append("Make sure both a valid email address and phone number are clearly listed at the top.")

    return {
        "role": role,
        "score": score,
        "word_count": word_count,
        "matched_keywords": matched,
        "missing_keywords": missing,
        "checks": checks,
        "tips": tips,
    }


@bp.get("/roles")
def list_roles():
    return jsonify(roles=_site_roles())


@bp.post("/check")
def check_resume():
    if request.content_type and "multipart/form-data" in request.content_type:
        role = (request.form.get("role") or "Full Stack Developer").strip()
        up = request.files.get("file")
        raw_text = _extract_pdf_text(up) if (up and up.filename) else (request.form.get("resume_text") or "").strip()
    else:
        b = request.get_json(silent=True) or {}
        role = (b.get("role") or "Full Stack Developer").strip()
        raw_text = (b.get("resume_text") or "").strip() or _combine_builder_text(b)

    if len(raw_text.strip()) < 20:
        bad("Add your resume details, paste resume text, or upload a PDF/TXT file to check.")
    return jsonify(analyze_resume(role, raw_text))


@bp.post("/generate")
def generate_resume_pdf():
    b = request.get_json(silent=True) or {}
    name = text(b, "name", 120, True, "Full name")
    email = text(b, "email", 160, True, "Email")
    role = text(b, "role", 120, True, "Target role")
    phone = text(b, "phone", 40)
    location = text(b, "location", 100)
    linkedin = text(b, "linkedin", 250)
    github = text(b, "github", 250)
    summary = text(b, "summary", 1500)
    skills = text(b, "skills", 1200)
    projects = text(b, "projects", 3000)
    experience = text(b, "experience", 3000)
    education = text(b, "education", 1500)
    certifications = text(b, "certifications", 1200)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
        title=f"{name} - Resume",
    )
    styles = getSampleStyleSheet()
    st_name = ParagraphStyle("RName", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=colors.HexColor("#111827"), spaceAfter=2)
    st_role = ParagraphStyle("RRole", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=colors.HexColor("#1d4ed8"), spaceAfter=3)
    st_meta = ParagraphStyle("RMeta", parent=styles["Normal"], fontName="Helvetica", fontSize=9.2, leading=13, textColor=colors.HexColor("#4b5563"), spaceAfter=6)
    st_head = ParagraphStyle("RHead", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=colors.HexColor("#111827"), spaceBefore=7, spaceAfter=3)
    st_body = ParagraphStyle("RBody", parent=styles["Normal"], fontName="Helvetica", fontSize=9.6, leading=13.8, textColor=colors.HexColor("#1f2937"), spaceAfter=3)

    story = [
        Paragraph(escape(name), st_name),
        Paragraph(escape(role), st_role),
    ]
    contact_parts = [p for p in (email, phone, location, linkedin, github) if p]
    if contact_parts:
        story.append(Paragraph(escape("  |  ".join(contact_parts)), st_meta))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#d1d5db"), spaceAfter=4))

    def add_section(heading, content):
        if not content:
            return
        story.append(Paragraph(escape(heading.upper()), st_head))
        for line in content.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith(("-", "*", "•")):
                line = "• " + line.lstrip("-*• ").strip()
            story.append(Paragraph(escape(line), st_body))
        story.append(Spacer(1, 2))

    add_section("Professional Summary", summary)
    add_section("Technical & Core Skills", skills)
    add_section("Projects", projects)
    add_section("Experience & Internships", experience)
    add_section("Education", education)
    add_section("Certifications & Achievements", certifications)

    doc.build(story)
    buf.seek(0)
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-") or "Candidate"
    return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=f"Resume-{safe_name}.pdf")
