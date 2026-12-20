from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.services.db import get_db
from app.services.gap_engine import compute_gap_analysis, compute_skill_roi

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.post("/{job_id}")
def run_analysis(job_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    job = db.get_item(f"USER#{uid}", f"JOB#{job_id}", user_id=uid)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    user_skills = db.query_by_prefix(f"USER#{uid}", "USERSKILL#", user_id=uid)
    result = compute_gap_analysis(user_skills, job.get("requirements", []))
    analysis_id = uuid.uuid4().hex[:12]
    now = datetime.now(timezone.utc).isoformat()

    item = {
        "PK": f"USER#{uid}",
        "SK": f"ANALYSIS#{analysis_id}",
        "GSI1PK": f"JOB#{job_id}",
        "GSI1SK": f"ANALYSIS#{analysis_id}",
        "id": analysis_id,
        "job_id": job_id,
        "job_title": job.get("title", "Target Role"),
        "company": job.get("company", ""),
        "is_sample": job.get("is_sample", False),
        "created_at": now,
        **result,
    }
    db.put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK", "GSI1PK", "GSI1SK")}


@router.get("")
def list_analyses(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    items = get_db().query_by_prefix(f"USER#{uid}", "ANALYSIS#", user_id=uid)
    items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return [{k: v for k, v in i.items() if k not in ("PK", "SK", "GSI1PK", "GSI1SK")} for i in items]


@router.get("/{analysis_id}")
def get_analysis(analysis_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    item = get_db().get_item(f"USER#{uid}", f"ANALYSIS#{analysis_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return {k: v for k, v in item.items() if k not in ("PK", "SK", "GSI1PK", "GSI1SK")}


@router.get("/{analysis_id}/skills")
def get_analysis_skills(analysis_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    item = get_db().get_item(f"USER#{uid}", f"ANALYSIS#{analysis_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return {"analysis_id": analysis_id, "skills": item.get("skills", [])}


@router.get("/{analysis_id}/roi")
def get_analysis_roi(analysis_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    item = get_db().get_item(f"USER#{uid}", f"ANALYSIS#{analysis_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    roi = compute_skill_roi(item.get("skills", []), item.get("total_weighted_possible"))
    current_score = float(item.get("readiness_score", 0.0))
    return {
        "analysis_id": analysis_id,
        "current_score": current_score,
        "max_possible_if_all_verified": 100.0,
        "roi": roi,
    }
