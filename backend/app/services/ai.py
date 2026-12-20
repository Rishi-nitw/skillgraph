from abc import ABC, abstractmethod
import hashlib
import json
import re
import time
from typing import Any, Dict, List, Optional, Type, TypeVar

import boto3
from pydantic import BaseModel, ValidationError, field_validator

from app.config import get_settings
from app.core.activity import activity_tracker
from app.core.rate_limit import rate_limiter
from app.core.security import strip_pii
from app.schemas import ExtractedSkill, JobExtractionOutput, JobRequirement, ResumeExtractionOutput
from app.services.db import get_db
from app.services.skills import KNOWN_SKILLS, normalize_skill

T = TypeVar("T", bound=BaseModel)


def _extract_json_block(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


class AIAdapter(ABC):
    @abstractmethod
    def extract_resume(self, text: str, user_id: str) -> ResumeExtractionOutput:
        pass

    @abstractmethod
    def extract_job(self, title: str, company: str, description: str, user_id: str) -> JobExtractionOutput:
        pass

    @abstractmethod
    def suggest_prerequisites(self, skills: List[str], user_id: str) -> Dict[str, List[str]]:
        pass

    @abstractmethod
    def generate_projects(self, role: str, missing_skills: List[str], difficulty: str, count: int, user_id: str) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def generate_quiz(self, skills: List[str], count: int, user_id: str) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def grade_short_answer(self, question: str, rubric: str, answer: str, user_id: str) -> Dict[str, Any]:
        pass


class DemoAIAdapter(AIAdapter):
    """Deterministic canned/heuristic AI Demo Mode when Bedrock is not configured."""

    def _record(self, user_id: str, operation: str, note: str = "AI Demo Mode") -> None:
        activity_tracker.record(
            user_id=user_id,
            service="AI (Demo)",
            operation=operation,
            mode="demo",
            region="local",
            model_id="demo-deterministic-v1",
            note=note,
        )

    def _detect_skills_in_text(self, text: str) -> List[str]:
        lower = text.lower()
        found: List[str] = []
        for canonical in KNOWN_SKILLS:
            pattern = re.escape(canonical.lower())
            if re.search(rf"(?<![a-z0-9]){pattern}(?![a-z0-9])", lower):
                found.append(canonical)
        # Common aliases
        for alias, target in [("reactjs", "React"), ("postgres", "PostgreSQL"), ("node", "Node.js"), ("rest api", "REST APIs"), ("restful", "REST APIs"), ("fastapi", "FastAPI"), ("pytest", "Testing"), ("unit test", "Testing"), ("ci/cd", "CI/CD"), ("machine learning", "Machine Learning")]:
            if alias in lower and target not in found:
                found.append(target)
        return found

    def extract_resume(self, text: str, user_id: str) -> ResumeExtractionOutput:
        self._record(user_id, "ExtractResume")
        cleaned = strip_pii(text)
        found = self._detect_skills_in_text(cleaned)
        if not found:
            found = ["Python", "SQL", "Git"]
        skills = [
            ExtractedSkill(
                name=normalize_skill(s),
                category="Backend" if s in ("Python", "FastAPI", "REST APIs", "PostgreSQL", "SQL", "Node.js") else "Cloud/DevOps" if s in ("Docker", "AWS", "CI/CD", "Kubernetes") else "Frontend" if s in ("React", "JavaScript", "TypeScript") else "Core",
                proficiency=1.5,
                evidence_source="resume_text",
                evidence_status="claimed",
                confidence=0.72,
            )
            for s in found
        ]
        return ResumeExtractionOutput(
            summary="Parsed in AI Demo Mode (deterministic skill extraction; resume keywords capped at Claimed).",
            skills=skills,
            education=[{"degree": "B.S. Computer Science (edit if needed)", "institution": "University", "year": "2025"}],
            experience=[],
            projects=[],
            certifications=[],
        )

    def extract_job(self, title: str, company: str, description: str, user_id: str) -> JobExtractionOutput:
        self._record(user_id, "ExtractJob")
        found = self._detect_skills_in_text(description)
        if not found:
            found = ["Python", "FastAPI", "REST APIs", "PostgreSQL", "Docker", "AWS", "Git", "Testing"]
        reqs: List[JobRequirement] = []
        for idx, skill in enumerate(found):
            importance = "must_have" if idx < 5 else ("preferred" if idx < 8 else "nice_to_have")
            expected = 3.0 if importance == "must_have" else (2.0 if importance == "preferred" else 1.5)
            reqs.append(
                JobRequirement(
                    skill=normalize_skill(skill),
                    importance=importance,
                    expected_proficiency=expected,
                    reason=f"Mentioned in job description for {title}.",
                    source_type="explicit",
                )
            )
        return JobExtractionOutput(
            title=title,
            company=company,
            summary=f"Extracted {len(reqs)} structured requirements in AI Demo Mode.",
            requirements=reqs,
        )

    def suggest_prerequisites(self, skills: List[str], user_id: str) -> Dict[str, List[str]]:
        self._record(user_id, "SuggestPrerequisites")
        return {}

    def generate_projects(self, role: str, missing_skills: List[str], difficulty: str, count: int, user_id: str) -> List[Dict[str, Any]]:
        self._record(user_id, "GenerateProjects")
        targets = missing_skills[:4] if missing_skills else ["FastAPI", "PostgreSQL", "Docker", "AWS"]
        templates = [
            {
                "title": f"Cloud-Ready {role} API Service",
                "problem": f"Teams hiring for {role} need production-minded APIs with clean data persistence, tests, and containerized deployment.",
                "objectives": [f"Demonstrate hands-on proficiency in {', '.join(targets[:3])}", "Ship automated unit and integration tests", "Containerize and deploy with clear docs"],
                "why_it_matters": f"Directly addresses your highest-weighted missing skills for {role}.",
                "skills_demonstrated": targets,
                "stack": ["Python", "FastAPI", "PostgreSQL", "Docker", "pytest"],
                "difficulty": difficulty,
                "architecture": "Client -> HTTP API (FastAPI) -> Service Layer -> PostgreSQL (Docker Compose) -> CI test pipeline",
                "db_design": "users, resources, audit_logs tables with foreign keys and created_at indexes",
                "endpoints": ["POST /api/items", "GET /api/items", "GET /api/items/{id}", "DELETE /api/items/{id}", "GET /health"],
                "milestones": ["Scaffold FastAPI app & Pydantic schemas", "Add PostgreSQL persistence & migrations", "Write pytest suite covering happy & error paths", "Add Dockerfile & docker-compose.yml", "Document architecture & API in README"],
                "testing": "Use pytest + httpx TestClient for route and service tests; aim for core CRUD coverage.",
                "deployment": "Containerize with Dockerfile and deploy to AWS App Runner, Lambda (Mangum), or ECS.",
                "repo_deliverables": ["README.md with architecture diagram", "Dockerfile", "tests/ directory", "GitHub Actions CI workflow"],
                "demo_checklist": ["Live API docs (/docs)", "Passing pytest screenshot", "Running Docker container", "Clean commit history"],
            },
            {
                "title": f"Event-Driven Telemetry & Job Worker",
                "problem": "Early-career backend candidates rarely prove async processing, observability, and cloud hygiene.",
                "objectives": ["Build structured logging & metrics endpoints", "Implement reliable background job handling", "Validate failure & retry logic"],
                "why_it_matters": "Upgrades missing engineering maturity skills from claimed to demonstrated.",
                "skills_demonstrated": targets[-3:],
                "stack": ["Python", "FastAPI", "Docker", "AWS", "GitHub Actions"],
                "difficulty": difficulty,
                "architecture": "REST API -> Task Queue -> Worker -> Structured JSON logs -> Health dashboard",
                "db_design": "jobs(id, status, payload, retries, created_at)",
                "endpoints": ["POST /api/jobs", "GET /api/jobs/{id}", "GET /api/metrics"],
                "milestones": ["Design job state machine", "Implement worker retry logic", "Add structured JSON logging", "Write unit tests for retries"],
                "testing": "Unit test state transitions and error handling with mocked external calls.",
                "deployment": "Deploy API and worker with IaC (SAM template or Docker Compose).",
                "repo_deliverables": ["ARCHITECTURE.md", "Dockerfile", "tests/", "Sample payload JSON"],
                "demo_checklist": ["Submit job & poll completion", "Show retry on failure", "Show structured log output"],
            },
        ]
        return templates[:count]

    def generate_quiz(self, skills: List[str], count: int, user_id: str) -> List[Dict[str, Any]]:
        self._record(user_id, "GenerateQuiz")
        per_skill_bank: Dict[str, List[Dict[str, Any]]] = {
            "Python": [
                {"type": "mcq", "prompt": "Which Python data structure preserves insertion order and maps unique keys to values?", "options": ["dict", "set", "tuple", "frozenset"], "correct_answer": "dict", "rubric": "Python 3.7+ dicts preserve insertion order."},
                {"type": "true_false", "prompt": "True or False: In Python, a list comprehension creates a new list in memory.", "options": ["True", "False"], "correct_answer": "True", "rubric": "Use generator expressions for lazy evaluation."},
                {"type": "short_answer", "prompt": "Briefly explain the difference between a list and a tuple in Python.", "options": [], "correct_answer": "", "rubric": "Lists are mutable; tuples are immutable."},
            ],
            "FastAPI": [
                {"type": "true_false", "prompt": "True or False: Pydantic validates request body types automatically before FastAPI executes the route handler.", "options": ["True", "False"], "correct_answer": "True", "rubric": "FastAPI uses Pydantic for runtime request validation."},
                {"type": "mcq", "prompt": "Which FastAPI decorator registers an HTTP GET endpoint?", "options": ["@app.get", "@app.fetch", "@app.read", "@app.route_get"], "correct_answer": "@app.get", "rubric": "Standard FastAPI routing decorator."},
                {"type": "mcq", "prompt": "Where does FastAPI automatically serve interactive OpenAPI (Swagger) docs by default?", "options": ["/docs", "/swagger-ui", "/api-help", "/openapi-ui"], "correct_answer": "/docs", "rubric": "FastAPI serves Swagger UI at /docs."},
            ],
            "REST APIs": [
                {"type": "mcq", "prompt": "Which HTTP status code is most appropriate when a resource is successfully created via POST?", "options": ["200 OK", "201 Created", "204 No Content", "400 Bad Request"], "correct_answer": "201 Created", "rubric": "Standard REST semantics."},
                {"type": "true_false", "prompt": "True or False: A PUT request to replace a resource is intended to be idempotent.", "options": ["True", "False"], "correct_answer": "True", "rubric": "Repeating the same PUT yields the same state."},
                {"type": "mcq", "prompt": "Which HTTP status code indicates the client is not authenticated?", "options": ["401 Unauthorized", "403 Forbidden", "404 Not Found", "500 Server Error"], "correct_answer": "401 Unauthorized", "rubric": "401 is unauthenticated; 403 is forbidden."},
            ],
            "PostgreSQL": [
                {"type": "true_false", "prompt": "True or False: Adding an index on a frequently queried foreign key column can speed up JOIN operations.", "options": ["True", "False"], "correct_answer": "True", "rubric": "Indexes speed up lookups at the cost of write overhead."},
                {"type": "mcq", "prompt": "Which PostgreSQL constraint guarantees every row in a column has a distinct non-null identifier?", "options": ["PRIMARY KEY", "CHECK", "DEFAULT", "INDEX"], "correct_answer": "PRIMARY KEY", "rubric": "PRIMARY KEY enforces UNIQUE and NOT NULL."},
                {"type": "mcq", "prompt": "Which PostgreSQL type stores indexed binary JSON documents efficiently?", "options": ["JSONB", "TEXTJSON", "BLOB", "CHAR"], "correct_answer": "JSONB", "rubric": "JSONB supports indexing and faster querying."},
            ],
            "SQL": [
                {"type": "mcq", "prompt": "Which SQL clause filters grouped aggregate results after GROUP BY?", "options": ["HAVING", "WHERE", "ORDER BY", "DISTINCT"], "correct_answer": "HAVING", "rubric": "WHERE filters rows; HAVING filters groups."},
                {"type": "true_false", "prompt": "True or False: An INNER JOIN returns only rows that have matching values in both tables.", "options": ["True", "False"], "correct_answer": "True", "rubric": "Use LEFT JOIN to keep unmatched left rows."},
                {"type": "mcq", "prompt": "Which SQL keyword removes duplicate rows from a SELECT result set?", "options": ["DISTINCT", "UNIQUE", "FILTER", "GROUP"], "correct_answer": "DISTINCT", "rubric": "SELECT DISTINCT deduplicates result rows."},
            ],
            "Docker": [
                {"type": "mcq", "prompt": "What is the primary benefit of a multi-stage Dockerfile build?", "options": ["Allows running two databases", "Produces a smaller, safer final image", "Bypasses unit tests", "Replaces Git"], "correct_answer": "Produces a smaller, safer final image", "rubric": "Separating build dependencies from runtime image reduces size."},
                {"type": "true_false", "prompt": "True or False: A Docker container shares the host OS kernel rather than booting a full guest OS.", "options": ["True", "False"], "correct_answer": "True", "rubric": "Containers use OS-level virtualization."},
                {"type": "mcq", "prompt": "Which file excludes build artifacts or secrets from being sent to the Docker build context?", "options": [".dockerignore", ".gitignore", "Dockerfile.skip", "docker.exclude"], "correct_answer": ".dockerignore", "rubric": ".dockerignore keeps the build context small and safe."},
            ],
            "Git": [
                {"type": "mcq", "prompt": "Which Git command creates a new branch and switches to it immediately?", "options": ["git checkout -b name", "git init name", "git branch --delete name", "git push name"], "correct_answer": "git checkout -b name", "rubric": "git switch -c name also works."},
                {"type": "true_false", "prompt": "True or False: git commit saves your staged changes only to your local repository, not the remote.", "options": ["True", "False"], "correct_answer": "True", "rubric": "Use git push to send commits to a remote."},
                {"type": "mcq", "prompt": "Which Git command shows the commit history of the current branch?", "options": ["git log", "git stage", "git clone", "git tag"], "correct_answer": "git log", "rubric": "git log lists commit history."},
            ],
            "Testing": [
                {"type": "short_answer", "prompt": "Briefly explain why unit tests should avoid making real calls to external paid APIs.", "options": [], "correct_answer": "", "rubric": "Answer should mention reliability/determinism, speed, cost, or isolation using mocks."},
                {"type": "true_false", "prompt": "True or False: Mocking external dependencies makes unit tests faster and more deterministic.", "options": ["True", "False"], "correct_answer": "True", "rubric": "Mocks isolate the unit under test."},
                {"type": "mcq", "prompt": "In pytest, what naming prefix is discovered automatically for test functions?", "options": ["test_", "check_", "run_", "spec_"], "correct_answer": "test_", "rubric": "pytest discovers test_*.py and def test_*."},
            ],
            "AWS": [
                {"type": "mcq", "prompt": "Which AWS service is best suited for private object storage such as uploaded resumes?", "options": ["Amazon S3", "AWS Lambda", "Amazon Route 53", "Amazon SQS"], "correct_answer": "Amazon S3", "rubric": "S3 stores objects with encryption and presigned URLs."},
                {"type": "true_false", "prompt": "True or False: IAM least privilege means granting only the exact permissions a service needs.", "options": ["True", "False"], "correct_answer": "True", "rubric": "Least privilege minimizes blast radius."},
                {"type": "mcq", "prompt": "Which AWS service is a serverless NoSQL key-value/document database?", "options": ["Amazon DynamoDB", "Amazon EBS", "Amazon CloudFront", "Amazon VPC"], "correct_answer": "Amazon DynamoDB", "rubric": "DynamoDB supports single-table PK/SK + GSI access patterns."},
            ],
            "JavaScript": [
                {"type": "mcq", "prompt": "Which JavaScript keyword declares a block-scoped variable that cannot be reassigned?", "options": ["const", "var", "let", "static"], "correct_answer": "const", "rubric": "const prevents reassignment of the binding."},
                {"type": "true_false", "prompt": "True or False: === in JavaScript checks both value and type equality.", "options": ["True", "False"], "correct_answer": "True", "rubric": "Strict equality avoids implicit coercion."},
                {"type": "mcq", "prompt": "Which method transforms each item in an array and returns a new array of the same length?", "options": ["map()", "forEach()", "filter()", "push()"], "correct_answer": "map()", "rubric": "map() returns a transformed array."},
            ],
            "React": [
                {"type": "mcq", "prompt": "Which React hook manages local state inside a functional component?", "options": ["useState", "useRoute", "useStyle", "useClass"], "correct_answer": "useState", "rubric": "useState returns [state, setState]."},
                {"type": "true_false", "prompt": "True or False: Each item rendered inside a React list should have a stable unique key prop.", "options": ["True", "False"], "correct_answer": "True", "rubric": "Keys help React reconcile list updates accurately."},
                {"type": "mcq", "prompt": "Which React hook runs side effects such as fetching data after render?", "options": ["useEffect", "useMemo", "useRef", "useId"], "correct_answer": "useEffect", "rubric": "useEffect synchronizes with external systems."},
            ],
            "CI/CD": [
                {"type": "true_false", "prompt": "True or False: Continuous Integration runs automated tests on every pull request or push.", "options": ["True", "False"], "correct_answer": "True", "rubric": "CI catches regressions early."},
                {"type": "mcq", "prompt": "Where are GitHub Actions workflow YAML files stored in a repository?", "options": [".github/workflows/", "ci/actions/", ".git/hooks/", "workflows/"], "correct_answer": ".github/workflows/", "rubric": "GitHub Actions reads YAML files from .github/workflows/."},
                {"type": "mcq", "prompt": "What is the main purpose of an automated deployment pipeline?", "options": ["Repeatable, low-error releases", "Eliminating code reviews", "Skipping backups", "Hiding logs"], "correct_answer": "Repeatable, low-error releases", "rubric": "Pipelines standardize build, test, and deploy steps."},
            ],
        }

        target = [normalize_skill(s) for s in (skills or ["Python", "REST APIs", "PostgreSQL"]) if s.strip()]
        seen: set = set()
        unique_skills = [s for s in target if not (s.lower() in seen or seen.add(s.lower()))]
        if not unique_skills:
            unique_skills = ["Python", "REST APIs"]

        per_skill_limit = max(2, min(3, count // len(unique_skills))) if count >= len(unique_skills) * 2 else 3
        questions: List[Dict[str, Any]] = []
        q_idx = 1
        for skill in unique_skills:
            if len(questions) >= count:
                break
            bank = per_skill_bank.get(skill)
            if bank:
                for q in bank[:per_skill_limit]:
                    if len(questions) >= count:
                        break
                    questions.append({"id": f"q{q_idx}", "skill": skill, **q})
                    q_idx += 1
            else:
                questions.append(
                    {
                        "id": f"q{q_idx}",
                        "skill": skill,
                        "type": "short_answer",
                        "prompt": f"Explain a real-world use case for {skill} and one key trade-off or best practice.",
                        "options": [],
                        "correct_answer": "",
                        "rubric": f"Clear explanation mentioning practical usage and trade-offs of {skill}.",
                    }
                )
                q_idx += 1
        return questions[:count]

    def grade_short_answer(self, question: str, rubric: str, answer: str, user_id: str) -> Dict[str, Any]:
        self._record(user_id, "GradeShortAnswer")
        text = answer.lower().strip()
        keywords = ["fast", "speed", "cost", "money", "reliab", "determin", "mock", "isolat", "flak", "offline", "rate"]
        hits = [k for k in keywords if k in text]
        passed = len(hits) >= 1 and len(text) >= 15
        score = 1.0 if len(hits) >= 2 else (0.7 if passed else 0.2)
        return {
            "score": score,
            "passed": passed,
            "explanation": "Graded in AI Demo Mode using rubric keyword matching." + (f" Matched concepts: {', '.join(hits)}." if hits else " Include concepts like speed, cost, determinism, or mocking."),
        }


class BedrockConverseAI(AIAdapter):
    """Real Amazon Bedrock Converse API adapter with Pydantic validation, retries, caching, and budget guard."""

    def __init__(self, model_id: str, region: str, max_tokens: int = 2048):
        self._model_id = model_id
        self._region = region
        self._max_tokens = max_tokens
        self._client = boto3.client("bedrock-runtime", region_name=region)

    def _converse_json(self, user_id: str, operation: str, system_prompt: str, user_prompt: str, cache_key_payload: str) -> Dict[str, Any]:
        rate_limiter.check_rate_limit(user_id, "ai")
        db = get_db()
        cache_hash = hashlib.sha256(f"{self._model_id}:{operation}:{cache_key_payload}".encode("utf-8")).hexdigest()[:24]
        cached = db.get_item(f"USER#{user_id}", f"CACHE#{cache_hash}", user_id=user_id)
        if cached and "payload" in cached:
            activity_tracker.record(
                user_id=user_id,
                service="Bedrock",
                operation=f"{operation} (cache_hit)",
                mode="aws",
                region=self._region,
                model_id=self._model_id,
                latency_ms=1.0,
            )
            return cached["payload"]

        rate_limiter.check_and_increment_daily_ai(user_id)
        last_err: Optional[Exception] = None
        for attempt in range(2):
            t0 = time.perf_counter()
            try:
                resp = self._client.converse(
                    modelId=self._model_id,
                    system=[{"text": system_prompt}],
                    messages=[{"role": "user", "content": [{"text": user_prompt}]}],
                    inferenceConfig={"maxTokens": self._max_tokens, "temperature": 0.1},
                )
                latency_ms = (time.perf_counter() - t0) * 1000
                usage = resp.get("usage", {})
                activity_tracker.record(
                    user_id=user_id,
                    service="Bedrock",
                    operation=operation,
                    mode="aws",
                    region=self._region,
                    model_id=self._model_id,
                    latency_ms=latency_ms,
                    input_tokens=usage.get("inputTokens"),
                    output_tokens=usage.get("outputTokens"),
                )
                text = resp["output"]["message"]["content"][0]["text"]
                data = json.loads(_extract_json_block(text))
                db.put_item({"PK": f"USER#{user_id}", "SK": f"CACHE#{cache_hash}", "payload": data}, user_id=user_id)
                return data
            except Exception as exc:
                last_err = exc
                activity_tracker.record(
                    user_id=user_id,
                    service="Bedrock",
                    operation=f"{operation} (retry {attempt + 1})",
                    mode="aws",
                    region=self._region,
                    model_id=self._model_id,
                    status="error",
                    note=str(exc)[:120],
                )
        raise RuntimeError(f"Bedrock call failed after retries: {last_err}")

    def extract_resume(self, text: str, user_id: str) -> ResumeExtractionOutput:
        cleaned = strip_pii(text)[:12000]
        raw = self._converse_json(
            user_id,
            "ExtractResume",
            "You extract structured resume data. Return ONLY valid JSON matching the schema: {summary, skills:[{name,category,proficiency(0-2),evidence_source,evidence_status:'claimed',confidence(0-1)}], education:[], experience:[], projects:[], certifications:[]}. Never invent skills.",
            f"Extract skills and sections from this redacted resume:\n{cleaned}",
            cleaned,
        )
        try:
            return ResumeExtractionOutput.model_validate(raw)
        except ValidationError as exc:
            raise ValueError(f"Malformed LLM resume output: {exc}")

    def extract_job(self, title: str, company: str, description: str, user_id: str) -> JobExtractionOutput:
        raw = self._converse_json(
            user_id,
            "ExtractJob",
            "Extract job requirements. Return ONLY valid JSON: {title, company, summary, requirements:[{skill, importance:'must_have'|'preferred'|'nice_to_have', expected_proficiency(1-4), reason, source_type:'explicit'|'inferred'}]}.",
            f"Title: {title}\nCompany: {company}\nDescription:\n{description[:12000]}",
            f"{title}:{company}:{description[:12000]}",
        )
        try:
            return JobExtractionOutput.model_validate(raw)
        except ValidationError as exc:
            raise ValueError(f"Malformed LLM job output: {exc}")

    def suggest_prerequisites(self, skills: List[str], user_id: str) -> Dict[str, List[str]]:
        raw = self._converse_json(
            user_id,
            "SuggestPrerequisites",
            "Return ONLY valid JSON mapping skill -> list of prerequisite skill names.",
            f"Skills: {skills}",
            ",".join(sorted(skills)),
        )
        return raw if isinstance(raw, dict) else {}

    def generate_projects(self, role: str, missing_skills: List[str], difficulty: str, count: int, user_id: str) -> List[Dict[str, Any]]:
        raw = self._converse_json(
            user_id,
            "GenerateProjects",
            "Return ONLY valid JSON: {projects:[{title, problem, objectives:[], why_it_matters, skills_demonstrated:[], stack:[], difficulty, architecture, db_design, endpoints:[], milestones:[], testing, deployment, repo_deliverables:[], demo_checklist:[]}]}.",
            f"Generate {count} {difficulty} portfolio projects for target role '{role}' proving: {missing_skills}.",
            f"{role}:{difficulty}:{count}:{','.join(missing_skills)}",
        )
        return raw.get("projects", [])[:count]

    def _validate_quiz_questions(self, raw_questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Validate LLM-generated questions; drop invalid MCQs / true_false items."""
        valid: List[Dict[str, Any]] = []
        for idx, q in enumerate(raw_questions):
            if not isinstance(q, dict):
                continue
            qtype = q.get("type", "")
            prompt = (q.get("prompt") or "").strip()
            skill = normalize_skill(q.get("skill") or "")
            options = q.get("options") or []
            correct = (q.get("correct_answer") or "").strip()
            if not prompt or not skill:
                continue
            if qtype == "mcq":
                if not isinstance(options, list) or not (3 <= len(options) <= 4):
                    continue
                if correct not in options:
                    continue
            elif qtype == "true_false":
                if options != ["True", "False"]:
                    continue
                if correct not in ("True", "False"):
                    continue
            elif qtype == "short_answer":
                pass
            else:
                continue
            valid.append(
                {
                    "id": q.get("id") or f"q{idx + 1}",
                    "skill": skill,
                    "type": qtype,
                    "prompt": prompt,
                    "options": options if qtype != "short_answer" else [],
                    "correct_answer": correct if qtype != "short_answer" else "",
                    "rubric": q.get("rubric") or "",
                }
            )
        return valid

    def generate_quiz(self, skills: List[str], count: int, user_id: str) -> List[Dict[str, Any]]:
        raw = self._converse_json(
            user_id,
            "GenerateQuiz",
            "Return ONLY valid JSON: {questions:[{id, skill, type:'mcq'|'true_false'|'short_answer', prompt, options:[], correct_answer, rubric}]}. Each question's skill MUST match what the question tests. MCQ needs 3-4 options with correct_answer exact match. true_false options must be ['True','False'].",
            f"Create {count} assessment questions covering: {skills}.",
            f"{count}:{','.join(skills)}",
        )
        valid = self._validate_quiz_questions(raw.get("questions", [])[:count])
        settings = get_settings()
        if settings.quiz_cross_check and valid:
            check_items = [
                {"id": q["id"], "type": q["type"], "prompt": q["prompt"], "options": q["options"]}
                for q in valid
                if q["type"] in ("mcq", "true_false")
            ]
            if check_items:
                try:
                    checked = self._converse_json(
                        user_id,
                        "CrossCheckQuiz",
                        "Answer each question accurately. Return ONLY valid JSON: {answers:{question_id: exact_answer_string}}.",
                        f"Questions:\n{json.dumps(check_items)}",
                        json.dumps(check_items, sort_keys=True),
                    )
                    ans_map = checked.get("answers", {}) if isinstance(checked, dict) else {}
                    valid = [
                        q
                        for q in valid
                        if q["type"] == "short_answer"
                        or str(ans_map.get(q["id"], q["correct_answer"])).strip().lower() == q["correct_answer"].strip().lower()
                    ]
                except Exception:
                    pass
        return valid[:count]

    def grade_short_answer(self, question: str, rubric: str, answer: str, user_id: str) -> Dict[str, Any]:
        return self._converse_json(
            user_id,
            "GradeShortAnswer",
            "Grade the answer against the rubric. Return ONLY valid JSON: {score(0-1), passed(bool), explanation}.",
            f"Question: {question}\nRubric: {rubric}\nStudent answer: {answer[:2000]}",
            f"{question}:{answer[:2000]}",
        )


_ai_instance: Optional[AIAdapter] = None


def get_ai() -> AIAdapter:
    global _ai_instance
    if _ai_instance is None:
        settings = get_settings()
        if settings.ai_mode == "aws":
            _ai_instance = BedrockConverseAI(settings.bedrock_model_id, settings.aws_region, settings.bedrock_max_tokens)
        else:
            _ai_instance = DemoAIAdapter()
    return _ai_instance
