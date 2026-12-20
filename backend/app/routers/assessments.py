from collections import defaultdict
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
    per_skill_stats: dict = defaultdict(lambda: {"questions": 0, "correct": 0, "earned": 0.0})
    now = datetime.now(timezone.utc).isoformat()

    for q in questions:
        qid = q["id"]
        skill_norm = normalize_skill(q.get("skill", "")) or "General"
        user_ans = (answer_map.get(qid) or "").strip()
        qtype = q.get("type", "mcq")
        if not user_ans:
            score = 0.0
            passed = False
            explanation = "Question was not answered (0 points)."
        elif qtype in ("mcq", "true_false"):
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
        per_skill_stats[skill_norm]["questions"] += 1
        per_skill_stats[skill_norm]["earned"] += score
        if passed:
            per_skill_stats[skill_norm]["correct"] += 1

        results.append(
            {
                "question_id": qid,
                "skill": skill_norm,
                "prompt": q.get("prompt"),
                "user_answer": user_ans,
                "score": round(score * 100),
                "passed": passed,
                "explanation": explanation,
            }
        )

    skill_summary = []
    verified_skills = []
    for skill_norm, st in sorted(per_skill_stats.items()):
        q_count = st["questions"]
        correct_count = st["correct"]
        pct = round((st["earned"] / q_count) * 100.0, 1) if q_count > 0 else 0.0
        # Verification rule: requires >= 2 questions for that skill AND >= 70% score
        is_verified = q_count >= 2 and pct >= 70.0
        skill_summary.append(
            {
                "skill": skill_norm,
                "questions": q_count,
                "correct": correct_count,
                "pct": pct,
                "verified": is_verified,
            }
        )

        sk = f"USERSKILL#{skill_norm.lower()}"
        existing = db.get_item(f"USER#{uid}", sk, user_id=uid)
        existing_status = existing.get("evidence_status") if existing else None

        if is_verified:
            verified_skills.append(skill_norm)
            rec = existing or {
                "PK": f"USER#{uid}",
                "SK": sk,
                "name": skill_norm,
                "category": get_skill_category(skill_norm),
            }
            rec["evidence_status"] = "verified"
            rec["proficiency"] = max(float(rec.get("proficiency", 3.0)), 3.2)
            rec["evidence_source"] = f"assessment:{payload.assessment_id}"
            rec["updated_at"] = now
            db.put_item(rec, user_id=uid)
        elif q_count == 1 and correct_count == 1 and existing_status != "verified":
            # Single passed question can reach at most demonstrated-equivalent credit
            rec = existing or {
                "PK": f"USER#{uid}",
                "SK": sk,
                "name": skill_norm,
                "category": get_skill_category(skill_norm),
            }
            rec["evidence_status"] = "demonstrated"
            rec["proficiency"] = max(float(rec.get("proficiency", 2.0)), 2.5)
            rec["evidence_source"] = f"assessment:{payload.assessment_id}:partial"
            rec["updated_at"] = now
            db.put_item(rec, user_id=uid)

    total_pct = round((earned / len(questions)) * 100.0, 1) if questions else 0.0
    item["status"] = "completed"
    item["score_pct"] = total_pct
    item["passed"] = total_pct >= 70.0
    item["results"] = results
    item["skill_summary"] = skill_summary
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
