"""Public Resume Builder, Keyword Checker, and Jake's Resume Template PDF Generator (/api/resume/*)."""
import io
import re
from xml.sax.saxutils import escape

from flask import Blueprint, jsonify, request, send_file
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import db
from security import auth, bad, text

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
    "Commerce Intern": [
        "excel", "accounting", "tally", "gst", "financial analysis", "bookkeeping",
        "reporting", "communication", "powerpoint", "sql", "coordination", "operations",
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
    if "commerce" in low or "finance" in low or "account" in low:
        return ROLE_KEYWORDS["Commerce Intern"]
    return DEFAULT_KEYWORDS


def _site_roles():
    try:
        rows = db.q("select title, track from open_roles where active order by track, title") or []
    except Exception:
        rows = []
    if rows:
        return [{"title": r["title"], "track": r.get("track") or "cs", "keywords": _keywords_for_role(r["title"])} for r in rows]
    return [{"title": t, "track": "commerce" if t in ("Commerce Intern", "Digital Marketing", "HR & Operations") else "cs", "keywords": _keywords_for_role(t)} for t in ROLE_KEYWORDS]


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


def _flatten_entries(val):
    if isinstance(val, list):
        return "\n".join(
            " ".join(str(v) for v in item.values() if v) if isinstance(item, dict) else str(item)
            for item in val
        )
    return str(val or "")


def _combine_builder_text(data):
    parts = [
        data.get("name", ""),
        data.get("email", ""),
        data.get("phone", ""),
        data.get("location", ""),
        data.get("linkedin", ""),
        data.get("github", ""),
        data.get("role", ""),
        data.get("coursework", ""),
        data.get("skills", ""),
        data.get("skills_tools", ""),
        data.get("skills_frameworks", ""),
        _flatten_entries(data.get("education_items")) or data.get("education", ""),
        _flatten_entries(data.get("project_items")) or data.get("projects", ""),
        _flatten_entries(data.get("experience_items")) or data.get("experience", ""),
        _flatten_entries(data.get("leadership_items")) or data.get("leadership", "") or data.get("certifications", ""),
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
    has_metrics = bool(re.search(r"\b\d+\s*(%|x|\+|users|students|hours|days|ms|sec|records|projects)\b", low))
    has_education = any(w in low for w in ("b.tech", "btech", "b.e", "b.com", "bcom", "mba", "bba", "bca", "mca", "b.sc", "bsc", "college", "university", "bachelor", "master", "degree", "education"))
    word_count = len(re.findall(r"\S+", raw_text or ""))

    checks = [
        {"label": "Contact info (email & phone)", "ok": has_email and has_phone},
        {"label": "LinkedIn / GitHub link", "ok": has_links},
        {"label": "Projects & action verbs", "ok": has_projects},
        {"label": "Education details", "ok": has_education},
        {"label": "Good length (120+ words)", "ok": word_count >= 120},
    ]

    kw_pct = round((len(matched) / len(keywords)) * 100) if keywords else 100
    contact_pct = (45 if has_email else 0) + (35 if has_phone else 0) + (20 if has_links else 0)
    proj_pct = (55 if has_projects else 15) + (45 if has_metrics else 15)
    edu_pct = 100 if has_education else 25
    fmt_pct = 100 if word_count >= 180 else (75 if word_count >= 120 else 45)

    breakdown = [
        {"label": "Personal Details", "score": min(100, contact_pct)},
        {"label": "Skills & Keywords", "score": kw_pct},
        {"label": "Projects & Impact", "score": min(100, proj_pct)},
        {"label": "Education", "score": edu_pct},
        {"label": "Format & ATS Parsing", "score": fmt_pct},
    ]

    kw_score = (len(matched) / len(keywords)) * 60 if keywords else 0
    sec_score = (sum(1 for c in checks if c["ok"]) / len(checks)) * 40
    score = min(100, round(kw_score + sec_score))
    potential_score = min(98, max(score + (12 if score < 85 else 4), score))

    issues = []
    fixes = []
    if missing:
        issues.append(f"Missing {len(missing)} high-value {role} keywords: {', '.join(missing[:5])}.")
        fixes.append(f"Include skills you know ({', '.join(missing[:5])}) inside Skills and project bullets.")
    if not has_metrics:
        issues.append("Project bullets lack quantified impact metrics (numbers, %, scale).")
        fixes.append("Quantify achievements with numbers, percentages, or user/time impact (e.g. 'Reduced load time by 40%').")
    if not has_links:
        issues.append("Missing LinkedIn or GitHub profile URL.")
        fixes.append("Add clickable GitHub and LinkedIn links in the header so recruiters can review your profile.")
    if not has_education:
        issues.append("Education section not clearly detected.")
        fixes.append("Include your degree, college/university name, and graduation year cleanly.")
    if word_count < 120:
        issues.append("Resume content is too brief for ATS parsers to extract full context.")
        fixes.append("Expand project bullets and add coursework/skills to reach 180–450 words.")
    if not (has_email and has_phone):
        issues.append("Complete contact information (email + phone) was not found.")
        fixes.append("Place both a valid email address and phone number cleanly at the top.")

    return {
        "role": role,
        "score": score,
        "potential_score": potential_score,
        "word_count": word_count,
        "matched_keywords": matched,
        "missing_keywords": missing,
        "checks": checks,
        "breakdown": breakdown,
        "issues": issues,
        "fixes": fixes,
        "tips": fixes,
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
@auth()
def generate_resume_pdf():
    """Render an ATS-verified single-page academic resume PDF (sign-in required)."""
    b = request.get_json(silent=True) or {}
    name = text(b, "name", 120, True, "Full name")
    email = text(b, "email", 160, True, "Email")
    role = text(b, "role", 120, True, "Target role")
    category = "commerce" if (b.get("category") or "").strip().lower() == "commerce" else "cs"
    phone = text(b, "phone", 40)
    location = text(b, "location", 100)
    linkedin = text(b, "linkedin", 250)
    github = text(b, "github", 250)
    coursework = text(b, "coursework", 800)

    skills = text(b, "skills", 1200)
    skills_tools = text(b, "skills_tools", 800)
    skills_frameworks = text(b, "skills_frameworks", 800)

    edu_items = b.get("education_items") if isinstance(b.get("education_items"), list) else []
    exp_items = b.get("experience_items") if isinstance(b.get("experience_items"), list) else []
    proj_items = b.get("project_items") if isinstance(b.get("project_items"), list) else []
    lead_items = b.get("leadership_items") if isinstance(b.get("leadership_items"), list) else []

    edu_text = text(b, "education", 1500)
    exp_text = text(b, "experience", 3000)
    proj_text = text(b, "projects", 3000)
    lead_text = text(b, "leadership", 1500) or text(b, "certifications", 1500)

    buf = io.BytesIO()
    usable_w = letter[0] - 1.0 * inch
    doc = SimpleDocTemplate(
        buf, pagesize=letter,
        leftMargin=0.5 * inch, rightMargin=0.5 * inch, topMargin=0.4 * inch, bottomMargin=0.4 * inch,
        title=f"{name} - Resume",
    )

    st_name = ParagraphStyle("JName", fontName="Times-Bold", fontSize=20, leading=23, alignment=TA_CENTER, textColor=colors.black, spaceAfter=2)
    st_city = ParagraphStyle("JCity", fontName="Times-Roman", fontSize=10, leading=12.5, alignment=TA_CENTER, textColor=colors.black, spaceAfter=2)
    st_contact = ParagraphStyle("JContact", fontName="Times-Roman", fontSize=9.5, leading=12.5, alignment=TA_CENTER, textColor=colors.black, spaceAfter=6)
    st_sec = ParagraphStyle("JSec", fontName="Times-Bold", fontSize=11, leading=13, alignment=TA_LEFT, textColor=colors.black, spaceBefore=7, spaceAfter=2)
    st_left_b = ParagraphStyle("JLb", fontName="Times-Bold", fontSize=10, leading=12, alignment=TA_LEFT, textColor=colors.black)
    st_right_b = ParagraphStyle("JRb", fontName="Times-Bold", fontSize=9.5, leading=12, alignment=TA_RIGHT, textColor=colors.black)
    st_left_i = ParagraphStyle("JLi", fontName="Times-Italic", fontSize=9.5, leading=11.5, alignment=TA_LEFT, textColor=colors.black)
    st_right_i = ParagraphStyle("JRi", fontName="Times-Italic", fontSize=9.5, leading=11.5, alignment=TA_RIGHT, textColor=colors.black)
    st_item = ParagraphStyle("JItem", fontName="Times-Roman", fontSize=9.5, leading=12, leftIndent=12, firstLineIndent=-8, spaceAfter=1.5, textColor=colors.black)
    st_skill = ParagraphStyle("JSkill", fontName="Times-Roman", fontSize=9.5, leading=12.5, leftIndent=8, spaceAfter=2, textColor=colors.black)

    story = [Paragraph(escape(name.upper()), st_name)]
    if location:
        story.append(Paragraph(escape(location), st_city))

    contact_links = []
    if phone:
        contact_links.append(escape(phone))
    contact_links.append(f'<a href="mailto:{escape(email)}"><u>{escape(email)}</u></a>')
    if linkedin:
        href = linkedin if linkedin.startswith("http") else f"https://{linkedin}"
        label = linkedin.replace("https://", "").replace("http://", "").rstrip("/")
        contact_links.append(f'<a href="{escape(href)}"><u>{escape(label)}</u></a>')
    if github:
        href = github if github.startswith("http") else f"https://{github}"
        label = github.replace("https://", "").replace("http://", "").rstrip("/")
        contact_links.append(f'<a href="{escape(href)}"><u>{escape(label)}</u></a>')
    story.append(Paragraph("  |  ".join(contact_links), st_contact))

    def section_heading(title):
        story.append(Paragraph(escape(title.upper()), st_sec))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.black, spaceBefore=0, spaceAfter=4))

    def two_col(left_p, right_p):
        t = Table([[left_p, right_p]], colWidths=[usable_w * 0.72, usable_w * 0.28])
        t.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(t)

    def add_bullets(raw_bullets):
        for line in str(raw_bullets or "").splitlines():
            clean = line.strip().lstrip("-*• ").strip()
            if clean:
                story.append(Paragraph(f"• &nbsp;{escape(clean)}", st_item))

    # 1. EDUCATION
    clean_edu = [e for e in edu_items if isinstance(e, dict) and (e.get("school") or e.get("degree"))]
    if clean_edu or edu_text:
        section_heading("Education")
        if clean_edu:
            for e in clean_edu:
                two_col(Paragraph(escape(str(e.get("school") or "")), st_left_b), Paragraph(escape(str(e.get("duration") or "")), st_right_b))
                if e.get("degree") or e.get("location"):
                    two_col(Paragraph(escape(str(e.get("degree") or "")), st_left_i), Paragraph(escape(str(e.get("location") or "")), st_right_i))
                story.append(Spacer(1, 3))
        else:
            add_bullets(edu_text)

    # 2. RELEVANT COURSEWORK (4-column Jake grid, Optional)
    cw_list = [c.strip() for c in re.split(r"[,;\n]+", coursework or "") if c.strip()]
    if cw_list:
        section_heading("Relevant Coursework")
        cols = 4
        rows_data = []
        for i in range(0, len(cw_list), cols):
            chunk = [Paragraph(f"• {escape(c)}", st_left_i) for c in cw_list[i:i + cols]]
            while len(chunk) < cols:
                chunk.append(Paragraph("", st_left_i))
            rows_data.append(chunk)
        cw_tbl = Table(rows_data, colWidths=[usable_w / cols] * cols)
        cw_tbl.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 1),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ]))
        story.append(cw_tbl)

    # 3. EXPERIENCE (Optional)
    clean_exp = [e for e in exp_items if isinstance(e, dict) and (e.get("company") or e.get("role"))]
    if clean_exp or exp_text:
        section_heading("Experience")
        if clean_exp:
            for e in clean_exp:
                two_col(Paragraph(escape(str(e.get("company") or "")), st_left_b), Paragraph(escape(str(e.get("duration") or "")), st_right_b))
                if e.get("role") or e.get("location"):
                    two_col(Paragraph(escape(str(e.get("role") or "")), st_left_i), Paragraph(escape(str(e.get("location") or "")), st_right_i))
                add_bullets(e.get("bullets"))
                story.append(Spacer(1, 3))
        else:
            add_bullets(exp_text)

    # 4. PROJECTS (Compulsory)
    clean_proj = [p for p in proj_items if isinstance(p, dict) and (p.get("title") or p.get("bullets"))]
    if clean_proj or proj_text:
        section_heading("Projects")
        if clean_proj:
            for p in clean_proj:
                t_str = f"<b>{escape(str(p.get('title') or ''))}</b>"
                if p.get("stack"):
                    t_str += f"  |  <i>{escape(str(p.get('stack')))}</i>"
                two_col(Paragraph(t_str, st_left_i), Paragraph(escape(str(p.get("date") or "")), st_right_b))
                add_bullets(p.get("bullets"))
                story.append(Spacer(1, 3))
        else:
            add_bullets(proj_text)

    # 5. SKILLS (Technical Skills for Science vs Skills for Commerce - Compulsory)
    if skills or skills_tools or skills_frameworks:
        section_heading("Technical Skills" if category == "cs" else "Skills & Tools")
        if category == "cs":
            if skills:
                story.append(Paragraph(f"<b>Languages &amp; Core:</b> {escape(skills)}", st_skill))
            if skills_frameworks:
                story.append(Paragraph(f"<b>Technologies / Frameworks:</b> {escape(skills_frameworks)}", st_skill))
            if skills_tools:
                story.append(Paragraph(f"<b>Developer Tools:</b> {escape(skills_tools)}", st_skill))
        else:
            if skills:
                story.append(Paragraph(f"<b>Core Commerce Skills:</b> {escape(skills)}", st_skill))
            if skills_frameworks:
                story.append(Paragraph(f"<b>Domain Expertise:</b> {escape(skills_frameworks)}", st_skill))
            if skills_tools:
                story.append(Paragraph(f"<b>Software &amp; Tools:</b> {escape(skills_tools)}", st_skill))

    # 6. LEADERSHIP / EXTRACURRICULAR (Optional)
    clean_lead = [l for l in lead_items if isinstance(l, dict) and (l.get("org") or l.get("title"))]
    if clean_lead or lead_text:
        section_heading("Leadership / Extracurricular")
        if clean_lead:
            for l in clean_lead:
                two_col(Paragraph(escape(str(l.get("org") or "")), st_left_b), Paragraph(escape(str(l.get("duration") or "")), st_right_b))
                if l.get("title") or l.get("location"):
                    two_col(Paragraph(escape(str(l.get("title") or "")), st_left_i), Paragraph(escape(str(l.get("location") or "")), st_right_i))
                add_bullets(l.get("bullets"))
        else:
            add_bullets(lead_text)

    doc.build(story)
    buf.seek(0)
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-") or "Candidate"
    return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=f"Resume-{safe_name}.pdf")
