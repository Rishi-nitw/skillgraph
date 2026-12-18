import os
import sys
import tempfile
from pathlib import Path

# Add backend to path and isolate test DB/storage
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

tmp_dir = tempfile.mkdtemp(prefix="skillgraph_test_")
os.environ["STORAGE_MODE"] = "local"
os.environ["DB_MODE"] = "local"
os.environ["AI_MODE"] = "demo"
os.environ["LOCAL_DB_PATH"] = str(Path(tmp_dir) / "test.db")
os.environ["LOCAL_STORAGE_DIR"] = str(Path(tmp_dir) / "storage")

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.schemas import ResumeExtractionOutput
from app.services.gap_engine import compute_gap_analysis
from app.services.graph_engine import build_skill_graph, has_cycle
from app.services.roadmap_engine import generate_roadmap
from app.services.skills import normalize_skill

client = TestClient(app)


def test_skill_normalization():
    assert normalize_skill("reactjs") == "React"
    assert normalize_skill("postgres") == "PostgreSQL"
    assert normalize_skill("py") == "Python"
    assert normalize_skill("rest api") == "REST APIs"


def test_gap_math_deterministic():
    user_skills = [
        {"name": "Python", "proficiency": 4.0, "evidence_status": "claimed"},  # capped at 2.0, mult 0.4
        {"name": "SQL", "proficiency": 3.0, "evidence_status": "verified"},    # mult 1.0
    ]
    reqs = [
        {"skill": "Python", "importance": "must_have", "expected_proficiency": 3.0},
        {"skill": "SQL", "importance": "must_have", "expected_proficiency": 3.0},
        {"skill": "Docker", "importance": "preferred", "expected_proficiency": 2.0},
    ]
    res = compute_gap_analysis(user_skills, reqs)
    assert res["readiness_score"] > 0
    assert res["counts"]["missing"] == 1
    python_row = next(s for s in res["skills"] if s["skill"] == "Python")
    assert python_row["current_proficiency"] == 2.0  # claimed cap enforced
    assert python_row["evidence_multiplier"] == 0.4


def test_graph_cycle_detection():
    assert has_cycle(["A", "B"], [("A", "B"), ("B", "A")]) is True
    assert has_cycle(["A", "B", "C"], [("A", "B"), ("B", "C")]) is False


def test_pydantic_rejects_malformed_llm_output():
    try:
        ResumeExtractionOutput.model_validate({"skills": [{"name": "Python", "proficiency": 99}]})
        assert False, "Expected ValidationError for proficiency > 4"
    except ValidationError:
        pass


def test_roadmap_ordering():
    gap_skills = [
        {"skill": "AWS", "importance": "preferred", "gap": 2.0, "priority_score": 4.0, "status": "missing"},
        {"skill": "FastAPI", "importance": "must_have", "gap": 3.0, "priority_score": 9.0, "status": "missing"},
    ]
    rm = generate_roadmap(gap_skills, hours_per_week=10, role="Backend Dev")
    assert rm["tasks"][0]["skill"] == "FastAPI"
    assert rm["total_hours"] > 0


def test_full_journey_and_user_isolation():
    # Register user A
    r1 = client.post("/api/auth/register", json={"email": "alice@example.com", "password": "password123", "full_name": "Alice"})
    assert r1.status_code == 201
    token_a = r1.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # Register user B
    r2 = client.post("/api/auth/register", json={"email": "bob@example.com", "password": "password123", "full_name": "Bob"})
    assert r2.status_code == 201
    headers_b = {"Authorization": f"Bearer {r2.json()['access_token']}"}

    # Load sample data for Alice
    sample = client.post("/api/profile/load-sample", headers=headers_a)
    assert sample.status_code == 200
    job_id = sample.json()["job_id"]

    # Bob cannot access Alice's job
    forbidden = client.get(f"/api/jobs/{job_id}", headers=headers_b)
    assert forbidden.status_code == 404

    # Run gap analysis for Alice
    analysis = client.post(f"/api/analysis/{job_id}", headers=headers_a)
    assert analysis.status_code == 200
    analysis_id = analysis.json()["id"]

    # Build SkillGraph
    graph = client.get(f"/api/skillgraph/{analysis_id}", headers=headers_a)
    assert graph.status_code == 200
    assert graph.json()["node_count"] >= 5

    # Generate roadmap and complete a task
    rm = client.post("/api/roadmap/generate", json={"analysis_id": analysis_id}, headers=headers_a)
    assert rm.status_code == 200
    rm_id = rm.json()["id"]
    task_id = rm.json()["tasks"][0]["id"]
    upd = client.put(f"/api/roadmap/{rm_id}/tasks/{task_id}", json={"status": "completed"}, headers=headers_a)
    assert upd.status_code == 200
    assert upd.json()["completion_pct"] > 0

    # Generate projects
    proj = client.post("/api/projects/generate", json={"analysis_id": analysis_id, "difficulty": "intermediate", "count": 2}, headers=headers_a)
    assert proj.status_code == 200
    assert len(proj.json()) == 2

    # Generate and submit assessment
    quiz = client.post("/api/assessments/generate", json={"analysis_id": analysis_id, "question_count": 3}, headers=headers_a)
    assert quiz.status_code == 200
    aid = quiz.json()["id"]
    sub = client.post(
        "/api/assessments/submit",
        json={"assessment_id": aid, "answers": [{"question_id": "q1", "answer": "201 Created"}]},
        headers=headers_a,
    )
    assert sub.status_code == 200

    # Dashboard summary reflects real stored data
    dash = client.get("/api/dashboard/summary", headers=headers_a)
    assert dash.status_code == 200
    assert dash.json()["has_analysis"] is True
    assert dash.json()["projects_count"] == 2
    assert dash.json()["assessments_completed"] == 1

    # AWS Proof health endpoint returns honest local status
    health_aws = client.get("/api/health/aws")
    assert health_aws.status_code == 200
    assert health_aws.json()["checks"]["s3"]["status"] == "not_aws"
    assert health_aws.json()["checks"]["bedrock"]["status"] == "not_aws"
