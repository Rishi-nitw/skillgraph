from typing import Dict, List

# Canonical skill list for normalization and deterministic detection
KNOWN_SKILLS: List[str] = [
    "Python", "JavaScript", "TypeScript", "SQL", "PostgreSQL", "MySQL",
    "Git", "REST APIs", "FastAPI", "Flask", "Django", "React", "Node.js",
    "Docker", "Kubernetes", "AWS", "CI/CD", "Testing", "Linux",
    "Data Analysis", "Machine Learning", "Deep Learning", "MLOps",
    "Full-Stack", "Cloud Deployment", "HTML", "CSS", "Redis", "GraphQL",
    "System Design", "Agile", "Terraform", "Serverless",
]

# Alias map (lowercase -> canonical)
SKILL_ALIASES: Dict[str, str] = {
    "py": "Python",
    "python3": "Python",
    "python 3": "Python",
    "js": "JavaScript",
    "ecmascript": "JavaScript",
    "ts": "TypeScript",
    "reactjs": "React",
    "react.js": "React",
    "react js": "React",
    "node": "Node.js",
    "nodejs": "Node.js",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "psql": "PostgreSQL",
    "rest": "REST APIs",
    "rest api": "REST APIs",
    "rest apis": "REST APIs",
    "restful": "REST APIs",
    "restful apis": "REST APIs",
    "fastapi": "FastAPI",
    "fast api": "FastAPI",
    "pytest": "Testing",
    "unittest": "Testing",
    "unit testing": "Testing",
    "automated testing": "Testing",
    "vitest": "Testing",
    "jest": "Testing",
    "k8s": "Kubernetes",
    "amazon web services": "AWS",
    "aws lambda": "AWS",
    "s3": "AWS",
    "dynamodb": "AWS",
    "github actions": "CI/CD",
    "cicd": "CI/CD",
    "ci/cd": "CI/CD",
    "ml": "Machine Learning",
    "dl": "Deep Learning",
    "fullstack": "Full-Stack",
    "full stack": "Full-Stack",
    "containerization": "Docker",
    "containers": "Docker",
    "version control": "Git",
    "github": "Git",
    "relational databases": "SQL",
    "database": "SQL",
}

SKILL_CATEGORIES: Dict[str, str] = {
    "Python": "Language",
    "JavaScript": "Language",
    "TypeScript": "Language",
    "SQL": "Data",
    "PostgreSQL": "Data",
    "MySQL": "Data",
    "Redis": "Data",
    "Data Analysis": "Data",
    "Machine Learning": "AI/ML",
    "Deep Learning": "AI/ML",
    "MLOps": "AI/ML",
    "FastAPI": "Backend",
    "Flask": "Backend",
    "Django": "Backend",
    "REST APIs": "Backend",
    "Node.js": "Backend",
    "GraphQL": "Backend",
    "React": "Frontend",
    "HTML": "Frontend",
    "CSS": "Frontend",
    "Full-Stack": "Full-Stack",
    "Docker": "Cloud/DevOps",
    "Kubernetes": "Cloud/DevOps",
    "AWS": "Cloud/DevOps",
    "CI/CD": "Cloud/DevOps",
    "Cloud Deployment": "Cloud/DevOps",
    "Terraform": "Cloud/DevOps",
    "Serverless": "Cloud/DevOps",
    "Git": "Engineering",
    "Testing": "Engineering",
    "Linux": "Engineering",
    "System Design": "Engineering",
}

# Curated prerequisite seed map: skill -> list of prerequisites
PREREQUISITE_SEED: Dict[str, List[str]] = {
    "Data Analysis": ["Python", "SQL"],
    "Machine Learning": ["Data Analysis"],
    "Deep Learning": ["Machine Learning"],
    "MLOps": ["Deep Learning", "Docker"],
    "React": ["JavaScript"],
    "TypeScript": ["JavaScript"],
    "Full-Stack": ["React", "REST APIs"],
    "Cloud Deployment": ["Full-Stack", "Docker"],
    "FastAPI": ["Python", "REST APIs"],
    "Flask": ["Python", "REST APIs"],
    "Django": ["Python", "SQL"],
    "PostgreSQL": ["SQL"],
    "Docker": ["Git", "Linux"],
    "Kubernetes": ["Docker"],
    "AWS": ["Docker", "REST APIs"],
    "Serverless": ["AWS", "Python"],
    "CI/CD": ["Git", "Testing"],
    "Testing": ["Python"],
    "System Design": ["REST APIs", "PostgreSQL"],
}

# Curated official documentation URLs (verified, well-known official sites only)
SKILL_RESOURCES: Dict[str, List[Dict[str, str]]] = {
    "Python": [{"title": "Official Python Docs", "url": "https://docs.python.org/3/", "type": "docs"}],
    "FastAPI": [{"title": "FastAPI Official Tutorial", "url": "https://fastapi.tiangolo.com/tutorial/", "type": "docs"}],
    "PostgreSQL": [{"title": "PostgreSQL Documentation", "url": "https://www.postgresql.org/docs/", "type": "docs"}],
    "SQL": [{"title": "PostgreSQL SQL Tutorial", "url": "https://www.postgresql.org/docs/current/tutorial-sql.html", "type": "docs"}],
    "Docker": [{"title": "Docker Get Started Docs", "url": "https://docs.docker.com/get-started/", "type": "docs"}],
    "AWS": [{"title": "AWS Documentation", "url": "https://docs.aws.amazon.com/", "type": "docs"}],
    "Git": [{"title": "Pro Git Book (Official)", "url": "https://git-scm.com/book/en/v2", "type": "docs"}],
    "Testing": [{"title": "pytest Documentation", "url": "https://docs.pytest.org/", "type": "docs"}],
    "React": [{"title": "React Official Docs", "url": "https://react.dev/learn", "type": "docs"}],
    "JavaScript": [{"title": "MDN JavaScript Guide", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "type": "docs"}],
    "TypeScript": [{"title": "TypeScript Handbook", "url": "https://www.typescriptlang.org/docs/handbook/intro.html", "type": "docs"}],
    "REST APIs": [{"title": "MDN HTTP Overview", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview", "type": "docs"}],
    "Kubernetes": [{"title": "Kubernetes Docs", "url": "https://kubernetes.io/docs/home/", "type": "docs"}],
}


def normalize_skill(name: str) -> str:
    raw = (name or "").strip()
    if not raw:
        return ""
    lower = raw.lower()
    if lower in SKILL_ALIASES:
        return SKILL_ALIASES[lower]
    for canonical in KNOWN_SKILLS:
        if canonical.lower() == lower:
            return canonical
    return raw.title() if raw.islower() else raw


def get_skill_category(name: str) -> str:
    canonical = normalize_skill(name)
    return SKILL_CATEGORIES.get(canonical, "General")


def get_skill_resources(name: str) -> List[Dict[str, str]]:
    canonical = normalize_skill(name)
    if canonical in SKILL_RESOURCES:
        return SKILL_RESOURCES[canonical]
    return [{"title": f"Search official docs for '{canonical}'", "url": "", "type": "search_term"}]
