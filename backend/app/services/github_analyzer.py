import base64
import re
from typing import Any, Dict, List, Set
from urllib.parse import urlparse

import httpx

from app.config import get_settings


def _parse_repo(repo_url: str) -> tuple[str, str]:
    parsed = urlparse(repo_url.strip())
    if parsed.netloc.lower() not in ("github.com", "www.github.com"):
        raise ValueError("Only public github.com repository URLs are supported.")
    parts = [p for p in parsed.path.strip("/").split("/") if p]
    if len(parts) < 2:
        raise ValueError("Repository URL must look like https://github.com/owner/repo")
    return parts[0], parts[1].replace(".git", "")


async def analyze_github_repo(repo_url: str) -> Dict[str, Any]:
    """
    Inspect a public GitHub repository using REST API with deterministic detectors.
    Never executes repository code.
    """
    owner, repo = _parse_repo(repo_url)
    settings = get_settings()
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "SkillGraph-Hackathon-App"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"

    base = f"https://api.github.com/repos/{owner}/{repo}"
    async with httpx.AsyncClient(timeout=15.0, headers=headers) as client:
        repo_resp = await client.get(base)
        if repo_resp.status_code == 404:
            raise ValueError("Repository not found or is private.")
        if repo_resp.status_code == 403:
            raise ValueError("GitHub API rate limit reached or access forbidden. Try adding GITHUB_TOKEN in .env.")
        repo_resp.raise_for_status()
        meta = repo_resp.json()

        default_branch = meta.get("default_branch", "main")
        langs_resp = await client.get(f"{base}/languages")
        languages = langs_resp.json() if langs_resp.status_code == 200 else {}

        tree_resp = await client.get(f"{base}/git/trees/{default_branch}?recursive=1")
        tree_items = tree_resp.json().get("tree", []) if tree_resp.status_code == 200 else []
        paths = [item.get("path", "") for item in tree_items if item.get("type") == "blob"]
        lower_paths = {p.lower() for p in paths}

        readme_text = ""
        readme_resp = await client.get(f"{base}/readme")
        if readme_resp.status_code == 200:
            encoded = readme_resp.json().get("content", "")
            readme_text = base64.b64decode(encoded).decode("utf-8", errors="ignore")[:4000]

        commits_resp = await client.get(f"{base}/commits?per_page=10")
        recent_commits = len(commits_resp.json()) if commits_resp.status_code == 200 and isinstance(commits_resp.json(), list) else 0

        # Sample requirements.txt / package.json if present
        sampled_deps = ""
        for dep_file in ("requirements.txt", "package.json", "backend/requirements.txt", "frontend/package.json"):
            if dep_file in lower_paths:
                actual = next((p for p in paths if p.lower() == dep_file), None)
                if actual:
                    fr = await client.get(f"{base}/contents/{actual}")
                    if fr.status_code == 200 and fr.json().get("content"):
                        sampled_deps += "\n" + base64.b64decode(fr.json()["content"]).decode("utf-8", errors="ignore")[:3000]

    # Deterministic detectors
    evidence_found: List[str] = []
    evidence_not_found: List[str] = []
    upgraded_skills: Set[str] = set()
    dep_lower = (sampled_deps + "\n" + readme_text).lower()

    if languages:
        evidence_found.append(f"Languages detected: {', '.join(list(languages.keys())[:6])}")
        for lang in languages.keys():
            if lang in ("Python", "JavaScript", "TypeScript", "SQL", "HTML", "CSS", "Dockerfile"):
                upgraded_skills.add("Docker" if lang == "Dockerfile" else lang)

    has_dockerfile = any("dockerfile" in p for p in lower_paths)
    if has_dockerfile:
        evidence_found.append("Dockerfile found (containerization signal).")
        upgraded_skills.add("Docker")
    else:
        evidence_not_found.append("No Dockerfile found.")

    has_tests = any(re.search(r"(^|/)tests?/", p) or "test_" in p or ".test." in p for p in lower_paths)
    if has_tests:
        evidence_found.append("Test directory or test files found.")
        upgraded_skills.add("Testing")
    else:
        evidence_not_found.append("No automated tests directory or test files detected.")

    has_ci = any(".github/workflows/" in p for p in lower_paths)
    if has_ci:
        evidence_found.append("GitHub Actions CI workflow detected.")
        upgraded_skills.add("CI/CD")
    else:
        evidence_not_found.append("No CI/CD workflow (.github/workflows/) found.")

    if readme_text:
        evidence_found.append(f"README present ({len(readme_text)} chars sampled).")
    else:
        evidence_not_found.append("No README found.")

    if "fastapi" in dep_lower:
        evidence_found.append("FastAPI referenced in dependencies/README.")
        upgraded_skills.add("FastAPI")
        upgraded_skills.add("REST APIs")
    if "postgres" in dep_lower or "psycopg" in dep_lower:
        evidence_found.append("PostgreSQL dependency/reference detected.")
        upgraded_skills.add("PostgreSQL")
    if "boto3" in dep_lower or "aws" in dep_lower:
        evidence_found.append("AWS/boto3 integration signal detected.")
        upgraded_skills.add("AWS")
    if "react" in dep_lower:
        evidence_found.append("React dependency/reference detected.")
        upgraded_skills.add("React")

    if recent_commits > 0:
        evidence_found.append(f"{recent_commits} recent commits inspected.")
        upgraded_skills.add("Git")

    improvements: List[str] = []
    if not has_tests:
        improvements.append("Add automated unit tests (e.g., pytest or Vitest) to demonstrate reliability.")
    if not has_dockerfile:
        improvements.append("Add a Dockerfile to prove containerization skills.")
    if not has_ci:
        improvements.append("Add a GitHub Actions workflow to run tests on every push.")
    if len(readme_text) < 200:
        improvements.append("Expand README with setup instructions, architecture overview, and screenshots.")

    return {
        "repo_url": repo_url,
        "owner": owner,
        "repo": repo,
        "description": meta.get("description") or "",
        "stars": meta.get("stargazers_count", 0),
        "default_branch": default_branch,
        "languages": languages,
        "file_count_sampled": len(paths),
        "recent_commits_sampled": recent_commits,
        "evidence_found": evidence_found,
        "evidence_not_found": evidence_not_found,
        "observations": {
            "has_tests": has_tests,
            "has_dockerfile": has_dockerfile,
            "has_ci": has_ci,
            "has_readme": bool(readme_text),
        },
        "improvements": improvements,
        "skills_upgraded_to_demonstrated": sorted(upgraded_skills),
        "confidence": 0.8 if len(evidence_found) >= 3 else 0.55,
        "limitations": "Static inspection of public GitHub metadata and sampled config files only. Code was NOT executed; a listed dependency does not prove deep proficiency.",
    }
