from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.schemas import AssessmentGenerateRequest, AssessmentSubmitRequest
from app.services.ai import get_ai
from app.services.db import get_db
from app.services.skills import get_skill_category, normalize_skill

router = APIRouter(prefix="/api/assessments", tags=["assessments"])


@router.post("/generate")
def generate_assessment(payload: AssessmentGenerateRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    target_skills = [normalize_skill(s) for s in payload.skills if s.strip()]
    if not target_skills and payload.analysis_id:
        analysis = db.get_item(f"USER#{uid}", f"ANALYSIS#{payload.analysis_id}", user_id=uid)
        if analysis:
            target_skills = [s["skill"] for s in analysis.get("skills", []) if s.get("importance") == "must_have"][:5]
    if not target_skills:
        target_skills = ["Python", "REST APIs", "PostgreSQL", "Docker", "Testing"]

    questions = get_ai().generate_quiz(target_skills, payload.question_count, user_id=uid)
    aid = uuid.uuid4().hex[:12]
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "PK": f"USER#{uid}",
        "SK": f"ASSESS#{aid}",
        "id": aid,
        "skills": target_skills,
        "questions": questions,
        "status": "in_progress",
        "created_at": now,
    }
    db.put_item(item, user_id=uid)
    # Hide correct_answer from the client payload before submission
    public_qs = [{k: v for k, v in q.items() if k != "correct_answer"} for q in questions]
    return {"id": aid, "skills": target_skills, "questions": public_qs, "status": "in_progress", "created_at": now}


@router.post("/submit")
def submit_assessment(payload: AssessmentSubmitRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    ai = get_ai()
    item = db.get_item(f"USER#{uid}", f"ASSESS#{payload.assessment_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    answer_map = {a.question_id: a.answer for a in payload.answers}
    results = []
    earned = 0.0
    questions = item.get("questions", [])
    verified_skills = []
    now = datetime.now(timezone.utc).isoformat()

    for q in questions:
        qid = q["id"]
        user_ans = (answer_map.get(qid) or "").strip()
        qtype = q.get("type", "mcq")
        if qtype in ("mcq", "true_false"):
            correct = (q.get("correct_answer") or "").strip().lower()
            passed = user_ans.lower() == correct
            score = 1.0 if passed else 0.0
            explanation = f"Expected answer: {q.get('correct_answer')}. {q.get('rubric', '')}"
        else:
            graded = ai.grade_short_answer(q.get("prompt", ""), q.get("rubric", ""), user_ans, user_id=uid)
            score = float(graded.get("score", 0.0))
            passed = bool(graded.get("passed", score >= 0.7))
            explanation = graded.get("explanation", "")

        earned += score
        if passed:
            norm = normalize_skill(q.get("skill", ""))
            if norm:
                verified_skills.append(norm)
                sk = f"USERSKILL#{norm.lower()}"
                existing = db.get_item(f"USER#{uid}", sk, user_id=uid) or {
                    "PK": f"USER#{uid}",
                    "SK": sk,
                    "name": norm,
                    "category": get_skill_category(norm),
                }
                existing["evidence_status"] = "verified"
                existing["proficiency"] = max(float(existing.get("proficiency", 3.0)), 3.2)
                existing["evidence_source"] = f"assessment:{payload.assessment_id}"
                existing["updated_at"] = now
                db.put_item(existing, user_id=uid)

        results.append(
            {
                "question_id": qid,
                "skill": q.get("skill"),
                "prompt": q.get("prompt"),
                "user_answer": user_ans,
                "score": round(score * 100),
                "passed": passed,
                "explanation": explanation,
            }
        )

    total_pct = round((earned / len(questions)) * 100.0, 1) if questions else 0.0
    item["status"] = "completed"
    item["score_pct"] = total_pct
    item["passed"] = total_pct >= 70.0
    item["results"] = results
    item["verified_skills"] = sorted(set(verified_skills))
    item["limitations"] = "Short knowledge assessment only. Does not execute code or evaluate production architecture under load."
    item["completed_at"] = now
    db.put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.get("/results")
def list_results(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    items = get_db().query_by_prefix(f"USER#{uid}", "ASSESS#", user_id=uid)
    items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return [{k: v for k, v in i.items() if k not in ("PK", "SK")} for i in items if i.get("status") == "completed"]
