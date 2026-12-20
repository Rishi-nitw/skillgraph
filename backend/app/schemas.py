from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, EmailStr


# --- Common Error Schema ---
class ErrorResponse(BaseModel):
    error: str
    detail: str
    request_id: Optional[str] = None


# --- Auth ---
class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=120)


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


# --- Profile & Onboarding ---
class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    target_role: Optional[str] = None
    hours_per_week: Optional[int] = Field(default=None, ge=1, le=80)
    experience_level: Optional[Literal["student", "entry", "early_career", "career_switcher"]] = None
    bio: Optional[str] = None
    onboarding_complete: Optional[bool] = None


# --- Resume Intelligence ---
class ExtractedSkill(BaseModel):
    name: str
    category: str = "General"
    proficiency: float = Field(default=1.0, ge=0.0, le=4.0)
    evidence_source: str = "resume_text"
    evidence_status: Literal["claimed", "demonstrated", "verified"] = "claimed"
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)


class ResumeExtractionOutput(BaseModel):
    summary: str = ""
    skills: List[ExtractedSkill] = Field(default_factory=list)
    education: List[Dict[str, Any]] = Field(default_factory=list)
    experience: List[Dict[str, Any]] = Field(default_factory=list)
    projects: List[Dict[str, Any]] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)


class ResumeConfirmRequest(BaseModel):
    skills: List[ExtractedSkill]
    education: List[Dict[str, Any]] = Field(default_factory=list)
    experience: List[Dict[str, Any]] = Field(default_factory=list)
    projects: List[Dict[str, Any]] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)


# --- Job Intelligence ---
class JobRequirement(BaseModel):
    skill: str
    importance: Literal["must_have", "preferred", "nice_to_have"] = "must_have"
    expected_proficiency: float = Field(default=3.0, ge=0.0, le=4.0)
    reason: str = ""
    source_type: Literal["explicit", "inferred"] = "explicit"


class JobExtractionOutput(BaseModel):
    title: str = "Target Role"
    company: str = ""
    summary: str = ""
    requirements: List[JobRequirement] = Field(default_factory=list)


class JobCreateRequest(BaseModel):
    title: str = Field(default="Target Role", min_length=1, max_length=200)
    company: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=30000)
    source_url: Optional[str] = Field(default=None, max_length=1000)
    is_sample: bool = False


class JobFromUrlRequest(BaseModel):
    url: str = Field(..., min_length=10, max_length=1000)
    title: Optional[str] = Field(default=None, max_length=200)
    company: Optional[str] = Field(default=None, max_length=200)


class JobUpdateRequest(BaseModel):
    title: Optional[str] = None
    company: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[List[JobRequirement]] = None


# --- SkillGraph ---
class SkillProgressUpdateRequest(BaseModel):
    status: Literal["claimed", "learning", "demonstrated", "verified"]
    notes: Optional[str] = None


# --- Roadmap ---
class RoadmapGenerateRequest(BaseModel):
    analysis_id: str
    hours_per_week: Optional[int] = Field(default=None, ge=1, le=80)


class RoadmapTaskUpdateRequest(BaseModel):
    status: Literal["not_started", "in_progress", "completed"]
    notes: Optional[str] = None


# --- Projects ---
class ProjectGenerateRequest(BaseModel):
    analysis_id: str
    difficulty: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    count: int = Field(default=2, ge=1, le=3)


class ProjectUpdateRequest(BaseModel):
    status: Optional[Literal["planned", "in_progress", "submitted", "completed"]] = None
    repo_url: Optional[str] = None
    deployed_url: Optional[str] = None
    completed_milestones: Optional[List[str]] = None
    notes: Optional[str] = None


# --- GitHub Evidence Analyzer ---
class GitHubAnalyzeRequest(BaseModel):
    repo_url: str = Field(..., min_length=10, max_length=300)
    analysis_id: Optional[str] = None


# --- Assessments ---
class AssessmentGenerateRequest(BaseModel):
    analysis_id: Optional[str] = None
    skills: List[str] = Field(default_factory=list, max_length=10)
    question_count: int = Field(default=6, ge=2, le=20)


class AssessmentAnswer(BaseModel):
    question_id: str
    answer: str


class AssessmentSubmitRequest(BaseModel):
    assessment_id: str
    answers: List[AssessmentAnswer]
