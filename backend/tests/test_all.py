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


def test_assessment_integrity_rules():
    from app.services.ai import BedrockConverseAI, DemoAIAdapter

    demo = DemoAIAdapter()
    qs = demo.generate_quiz(["Python", "REST APIs"], 6, user_id="u-demo")
    assert all(q["skill"] in ("Python", "REST APIs") for q in qs)
    # Check labels match content
    for q in qs:
        if "HTTP status code" in q["prompt"]:
            assert q["skill"] == "REST APIs"

    # Unknown skill falls back to short_answer
    unk = demo.generate_quiz(["QuantumBasketWeaving"], 2, user_id="u-demo")
    assert unk[0]["type"] == "short_answer"
    assert unk[0]["skill"] == "QuantumBasketWeaving"

    # Invalid LLM questions dropped
    ai_validator = BedrockConverseAI.__new__(BedrockConverseAI)
    cleaned = ai_validator._validate_quiz_questions([
        {"id": "ok1", "skill": "Python", "type": "mcq", "prompt": "Q?", "options": ["A", "B", "C"], "correct_answer": "A"},
        {"id": "bad1", "skill": "Python", "type": "mcq", "prompt": "Q?", "options": ["A", "B", "C"], "correct_answer": "Z"},
        {"id": "bad2", "skill": "Python", "type": "true_false", "prompt": "Q?", "options": ["Yes", "No"], "correct_answer": "Yes"},
    ])
    assert [q["id"] for q in cleaned] == ["ok1"]

    # Verification rule: 1 passed question stays non-verified; 2/3 becomes verified
    r = client.post("/api/auth/register", json={"email": "quizcheck@example.com", "password": "password123", "full_name": "Quiz User"})
    assert r.status_code == 201
    hdr = {"Authorization": f"Bearer {r.json()['access_token']}"}

    # Single question for Docker -> cannot verify
    from app.services.db import get_db
    uid = r.json()["user"]["user_id"]
    db = get_db()
    db.put_item({
        "PK": f"USER#{uid}",
        "SK": "ASSESS#oneq",
        "id": "oneq",
        "skills": ["Docker"],
        "questions": [
            {"id": "d1", "skill": "Docker", "type": "true_false", "prompt": "Container?", "options": ["True", "False"], "correct_answer": "True", "rubric": ""},
        ],
        "status": "in_progress",
    }, user_id=uid)
    sub1 = client.post("/api/assessments/submit", json={"assessment_id": "oneq", "answers": [{"question_id": "d1", "answer": "True"}]}, headers=hdr)
    assert sub1.status_code == 200
    assert sub1.json()["skill_summary"][0]["verified"] is False
    assert "Docker" not in sub1.json()["verified_skills"]

    # 2/3 correct for SQL -> verified
    db.put_item({
        "PK": f"USER#{uid}",
        "SK": "ASSESS#threeq",
        "id": "threeq",
        "skills": ["SQL"],
        "questions": [
            {"id": "s1", "skill": "SQL", "type": "true_false", "prompt": "Q1?", "options": ["True", "False"], "correct_answer": "True", "rubric": ""},
            {"id": "s2", "skill": "SQL", "type": "true_false", "prompt": "Q2?", "options": ["True", "False"], "correct_answer": "True", "rubric": ""},
            {"id": "s3", "skill": "SQL", "type": "true_false", "prompt": "Q3?", "options": ["True", "False"], "correct_answer": "False", "rubric": ""},
        ],
        "status": "in_progress",
    }, user_id=uid)
    sub2 = client.post("/api/assessments/submit", json={
        "assessment_id": "threeq",
        "answers": [
            {"question_id": "s1", "answer": "True"},
            {"question_id": "s2", "answer": "True"},
            {"question_id": "s3", "answer": "True"},  # wrong -> 2/3 = 66.7%, wait let's test 3/3 or 2/2
        ],
    }, headers=hdr)
    assert sub2.status_code == 200
    # 2/3 = 66.7% < 70% should NOT verify
    assert sub2.json()["skill_summary"][0]["verified"] is False

    # 2/2 correct for SQL -> 100% >= 70% -> verified!
    db.put_item({
        "PK": f"USER#{uid}",
        "SK": "ASSESS#twoq",
        "id": "twoq",
        "skills": ["SQL"],
        "questions": [
            {"id": "s1", "skill": "SQL", "type": "true_false", "prompt": "Q1?", "options": ["True", "False"], "correct_answer": "True", "rubric": ""},
            {"id": "s2", "skill": "SQL", "type": "true_false", "prompt": "Q2?", "options": ["True", "False"], "correct_answer": "True", "rubric": ""},
        ],
        "status": "in_progress",
    }, user_id=uid)
    sub3 = client.post("/api/assessments/submit", json={
        "assessment_id": "twoq",
        "answers": [
            {"question_id": "s1", "answer": "True"},
            {"question_id": "s2", "answer": "True"},
        ],
    }, headers=hdr)
    assert sub3.status_code == 200
    assert sub3.json()["skill_summary"][0]["verified"] is True
    assert "SQL" in sub3.json()["verified_skills"]


def test_skill_roi_math():
    from app.services.gap_engine import compute_skill_roi

    user_skills = [{"name": "Python", "proficiency": 3.5, "evidence_status": "verified"}]
    reqs = [
        {"skill": "Python", "importance": "must_have", "expected_proficiency": 3.0},
        {"skill": "Docker", "importance": "must_have", "expected_proficiency": 2.0},
        {"skill": "Redis", "importance": "nice_to_have", "expected_proficiency": 2.0},
    ]
    analysis = compute_gap_analysis(user_skills, reqs)
    roi = compute_skill_roi(analysis["skills"], analysis["total_weighted_possible"])
    assert all(r["delta_verified"] >= 0 for r in roi)
    # Sum of verified deltas equals 100 - current_score within rounding
    assert abs(sum(r["delta_verified"] for r in roi) - (100.0 - analysis["readiness_score"])) < 0.2
    # Strong skill (Python) has delta ~0
    py_row = next(r for r in roi if r["skill"] == "Python")
    assert py_row["delta_verified"] == 0.0
    # Missing must-have (Docker) outranks missing nice-to-have (Redis)
    docker_row = next(r for r in roi if r["skill"] == "Docker")
    redis_row = next(r for r in roi if r["skill"] == "Redis")
    assert docker_row["delta_verified"] > redis_row["delta_verified"]


def test_role_matcher_and_credential_integrity():
    r = client.post("/api/auth/register", json={"email": "cred@example.com", "password": "password123", "full_name": "Cred User"})
    assert r.status_code == 201
    hdr = {"Authorization": f"Bearer {r.json()['access_token']}"}
    uid = r.json()["user"]["user_id"]

    # Load sample (now includes 3 jobs)
    sample = client.post("/api/profile/load-sample", headers=hdr)
    assert sample.status_code == 200
    assert len(sample.json()["extra_job_ids"]) == 2

    # Role matcher ranks all 3 jobs
    m = client.get("/api/matcher/rank", headers=hdr)
    assert m.status_code == 200
    assert len(m.json()["jobs"]) == 3
    assert m.json()["best_fit_job_id"] == m.json()["jobs"][0]["job_id"]

    # Add a verified skill and a claimed skill
    from app.services.db import get_db
    db = get_db()
    db.put_item({"PK": f"USER#{uid}", "SK": "USERSKILL#python", "name": "Python", "evidence_status": "verified", "evidence_source": "assessment:1", "proficiency": 3.5}, user_id=uid)
    db.put_item({"PK": f"USER#{uid}", "SK": "USERSKILL#docker", "name": "Docker", "evidence_status": "claimed", "evidence_source": "resume_text", "proficiency": 1.0}, user_id=uid)

    # Create shareable credential
    created = client.post("/api/credential/create", headers=hdr)
    assert created.status_code == 200
    cid = created.json()["credential_id"]

    # Public fetch (no auth)
    pub = client.get(f"/api/credential/public/{cid}")
    assert pub.status_code == 200
    assert pub.json()["signature_valid"] is True
    # Only proven skills included; claimed excluded; no email/PII
    skill_names = [s["name"] for s in pub.json()["payload"]["skills"]]
    assert "Python" in skill_names
    assert "Docker" not in skill_names
    assert "email" not in pub.json()["payload"]

    # Tampering in storage makes signature_valid False
    rec = db.get_item(f"USER#{uid}", f"CREDENTIAL#{cid}", user_id=uid)
    rec["payload"]["readiness_score"] = 99.9
    db.put_item(rec, user_id=uid)
    tampered = client.get(f"/api/credential/public/{cid}")
    assert tampered.status_code == 200
    assert tampered.json()["signature_valid"] is False

    # Revoke returns 410
    rev = client.post(f"/api/credential/{cid}/revoke", headers=hdr)
    assert rev.status_code == 200
    gone = client.get(f"/api/credential/public/{cid}")
    assert gone.status_code == 410
