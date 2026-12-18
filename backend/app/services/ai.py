from abc import ABC, abstractmethod
import hashlib
import json
import re
import time
from typing import Any, Dict, List, Optional, Type, TypeVar

import boto3
from pydantic import BaseModel, ValidationError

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
        target = skills or ["FastAPI", "PostgreSQL", "Docker", "REST APIs", "Testing"]
        bank = [
            {
                "id": "q1",
                "skill": target[0] if len(target) > 0 else "REST APIs",
                "type": "mcq",
                "prompt": "Which HTTP status code is most appropriate when a resource is successfully created via POST?",
                "options": ["200 OK", "201 Created", "204 No Content", "400 Bad Request"],
                "correct_answer": "201 Created",
                "rubric": "Standard REST semantics.",
            },
            {
                "id": "q2",
                "skill": target[1] if len(target) > 1 else "PostgreSQL",
                "type": "true_false",
                "prompt": "True or False: Adding an index on a frequently queried foreign key column can speed up JOIN operations.",
                "options": ["True", "False"],
                "correct_answer": "True",
                "rubric": "Indexes speed up lookups at the cost of write overhead.",
            },
            {
                "id": "q3",
                "skill": target[2] if len(target) > 2 else "Docker",
                "type": "mcq",
                "prompt": "What is the primary benefit of a multi-stage Dockerfile build?",
                "options": ["Allows running two databases", "Produces a smaller, safer final image", "Bypasses unit tests", "Replaces Git"],
                "correct_answer": "Produces a smaller, safer final image",
                "rubric": "Separating build dependencies from runtime image reduces size and attack surface.",
            },
            {
                "id": "q4",
                "skill": target[3] if len(target) > 3 else "FastAPI",
                "type": "true_false",
                "prompt": "True or False: Pydantic validates request body types automatically before FastAPI executes the route handler.",
                "options": ["True", "False"],
                "correct_answer": "True",
                "rubric": "FastAPI uses Pydantic for runtime request validation.",
            },
            {
                "id": "q5",
                "skill": target[0] if len(target) > 0 else "Testing",
                "type": "short_answer",
                "prompt": "Briefly explain why unit tests should avoid making real calls to external paid APIs.",
                "options": [],
                "correct_answer": "",
                "rubric": "Answer should mention reliability/determinism, speed, cost, or isolation using mocks.",
            },
        ]
        return bank[:count]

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

    def generate_quiz(self, skills: List[str], count: int, user_id: str) -> List[Dict[str, Any]]:
        raw = self._converse_json(
            user_id,
            "GenerateQuiz",
            "Return ONLY valid JSON: {questions:[{id, skill, type:'mcq'|'true_false'|'short_answer', prompt, options:[], correct_answer, rubric}]}.",
            f"Create {count} assessment questions covering: {skills}.",
            f"{count}:{','.join(skills)}",
        )
        return raw.get("questions", [])[:count]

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
