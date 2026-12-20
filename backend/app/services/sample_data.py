"""Fictional sample data for one-click 'Load sample' onboarding. Clearly labeled as sample."""

SAMPLE_CANDIDATE_RESUME = {
    "filename": "sample_candidate_resume.txt",
    "text": (
        "Jordan Taylor (SAMPLE DATA)\n"
        "Computer Science Senior\n\n"
        "Skills: Python, SQL, Git, basic JavaScript, basic REST APIs\n\n"
        "Education: B.S. in Computer Science, 2026\n\n"
        "Projects:\n"
        "- Study Tracker CLI: Python script storing study logs in SQLite.\n"
        "- Personal Portfolio: Simple HTML/CSS/JavaScript static site.\n"
    ),
    "skills": [
        {"name": "Python", "category": "Language", "proficiency": 2.0, "evidence_source": "sample_resume", "evidence_status": "claimed", "confidence": 0.9},
        {"name": "SQL", "category": "Data", "proficiency": 1.8, "evidence_source": "sample_resume", "evidence_status": "claimed", "confidence": 0.85},
        {"name": "Git", "category": "Engineering", "proficiency": 1.8, "evidence_source": "sample_resume", "evidence_status": "claimed", "confidence": 0.85},
        {"name": "JavaScript", "category": "Language", "proficiency": 1.2, "evidence_source": "sample_resume", "evidence_status": "claimed", "confidence": 0.8},
        {"name": "REST APIs", "category": "Backend", "proficiency": 1.2, "evidence_source": "sample_resume", "evidence_status": "claimed", "confidence": 0.75},
    ],
    "education": [{"degree": "B.S. Computer Science", "institution": "Sample State University", "year": "2026"}],
    "experience": [],
    "projects": [
        {"name": "Study Tracker CLI", "description": "Python script storing study logs in SQLite."},
        {"name": "Personal Portfolio", "description": "Static HTML/CSS/JS website."},
    ],
    "certifications": [],
}

SAMPLE_JOB = {
    "title": "Junior Backend Developer",
    "company": "Acme Cloud Labs (Sample)",
    "description": (
        "We are hiring a Junior Backend Developer to build reliable APIs and cloud services.\n\n"
        "Must-have:\n"
        "- Python and FastAPI for building REST APIs\n"
        "- PostgreSQL relational database design and SQL querying\n"
        "- Git version control workflows\n"
        "- Automated Testing (pytest)\n\n"
        "Preferred:\n"
        "- Docker containerization\n"
        "- AWS fundamentals (S3, DynamoDB, Lambda)\n"
    ),
    "requirements": [
        {"skill": "Python", "importance": "must_have", "expected_proficiency": 3.0, "reason": "Core backend language.", "source_type": "explicit"},
        {"skill": "FastAPI", "importance": "must_have", "expected_proficiency": 3.0, "reason": "Primary API framework.", "source_type": "explicit"},
        {"skill": "REST APIs", "importance": "must_have", "expected_proficiency": 3.0, "reason": "API design and HTTP semantics.", "source_type": "explicit"},
        {"skill": "PostgreSQL", "importance": "must_have", "expected_proficiency": 2.5, "reason": "Production database.", "source_type": "explicit"},
        {"skill": "Docker", "importance": "preferred", "expected_proficiency": 2.0, "reason": "Containerized deployments.", "source_type": "explicit"},
        {"skill": "AWS", "importance": "preferred", "expected_proficiency": 2.0, "reason": "Cloud hosting and storage.", "source_type": "explicit"},
        {"skill": "Git", "importance": "must_have", "expected_proficiency": 2.5, "reason": "Daily team collaboration.", "source_type": "explicit"},
        {"skill": "Testing", "importance": "must_have", "expected_proficiency": 2.5, "reason": "Automated quality assurance.", "source_type": "explicit"},
    ],
}

SAMPLE_EXTRA_JOBS = [
    {
        "title": "Cloud Support / DevOps Associate",
        "company": "SkyScale Ops (Sample)",
        "description": (
            "SAMPLE DATA: Entry-level cloud/DevOps role supporting containerized AWS services, CI/CD, and monitoring.\n"
            "Must-have: AWS, Docker, Git, Linux, CI/CD.\nPreferred: Python, Testing."
        ),
        "requirements": [
            {"skill": "AWS", "importance": "must_have", "expected_proficiency": 2.5, "reason": "Core cloud platform.", "source_type": "explicit"},
            {"skill": "Docker", "importance": "must_have", "expected_proficiency": 2.5, "reason": "Container operations.", "source_type": "explicit"},
            {"skill": "Git", "importance": "must_have", "expected_proficiency": 2.0, "reason": "Config & IaC versioning.", "source_type": "explicit"},
            {"skill": "CI/CD", "importance": "must_have", "expected_proficiency": 2.0, "reason": "Automated pipelines.", "source_type": "explicit"},
            {"skill": "Python", "importance": "preferred", "expected_proficiency": 2.0, "reason": "Automation scripting.", "source_type": "explicit"},
            {"skill": "Testing", "importance": "preferred", "expected_proficiency": 2.0, "reason": "Deployment checks.", "source_type": "explicit"},
        ],
    },
    {
        "title": "Full-Stack Developer (Junior)",
        "company": "PixelForge Studio (Sample)",
        "description": (
            "SAMPLE DATA: Build modern web apps with React, JavaScript, REST APIs, and PostgreSQL.\n"
            "Must-have: JavaScript, React, REST APIs, Git.\nPreferred: PostgreSQL, Docker, Testing."
        ),
        "requirements": [
            {"skill": "JavaScript", "importance": "must_have", "expected_proficiency": 2.5, "reason": "Frontend language.", "source_type": "explicit"},
            {"skill": "React", "importance": "must_have", "expected_proficiency": 2.5, "reason": "UI framework.", "source_type": "explicit"},
            {"skill": "REST APIs", "importance": "must_have", "expected_proficiency": 2.5, "reason": "Backend integration.", "source_type": "explicit"},
            {"skill": "Git", "importance": "must_have", "expected_proficiency": 2.0, "reason": "Team collaboration.", "source_type": "explicit"},
            {"skill": "PostgreSQL", "importance": "preferred", "expected_proficiency": 2.0, "reason": "Data persistence.", "source_type": "explicit"},
            {"skill": "Docker", "importance": "preferred", "expected_proficiency": 2.0, "reason": "Local dev containers.", "source_type": "explicit"},
            {"skill": "Testing", "importance": "preferred", "expected_proficiency": 2.0, "reason": "UI & API testing.", "source_type": "explicit"},
        ],
    },
]
