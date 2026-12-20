from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.schemas import ProfileUpdateRequest
from app.services.db import get_db
from app.services.sample_data import SAMPLE_CANDIDATE_RESUME, SAMPLE_EXTRA_JOBS, SAMPLE_JOB
from app.services.storage import get_storage
from app.services.skills import normalize_skill

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("")
def get_profile(current_user: dict = Depends(get_current_user)):
    db = get_db()
    profile = db.get_item(f"USER#{current_user['user_id']}", "PROFILE", user_id=current_user["user_id"])
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return {k: v for k, v in profile.items() if k not in ("password_hash", "PK", "SK", "GSI1PK", "GSI1SK")}


@router.put("")
def update_profile(payload: ProfileUpdateRequest, current_user: dict = Depends(get_current_user)):
    db = get_db()
    uid = current_user["user_id"]
    profile = db.get_item(f"USER#{uid}", "PROFILE", user_id=uid)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")

    updates = payload.model_dump(exclude_none=True)
    profile.update(updates)
    profile["updated_at"] = datetime.now(timezone.utc).isoformat()
    db.put_item(profile, user_id=uid)
    return {k: v for k, v in profile.items() if k not in ("password_hash", "PK", "SK", "GSI1PK", "GSI1SK")}


@router.delete("/data")
def delete_my_data(current_user: dict = Depends(get_current_user)):
    """Delete all user records and uploaded S3/local resume objects."""
    db = get_db()
    storage = get_storage()
    uid = current_user["user_id"]
    resumes = db.query_by_prefix(f"USER#{uid}", "RESUME#", user_id=uid)
    for r in resumes:
        if r.get("storage_key"):
            storage.delete(r["storage_key"], user_id=uid)
    deleted_count = db.delete_all_for_user(uid)
    return {"deleted_records": deleted_count, "deleted_files": len(resumes)}


@router.post("/load-sample")
def load_sample_data(current_user: dict = Depends(get_current_user)):
    """One-click loader for clearly labeled sample candidate resume + Junior Backend Developer JD."""
    db = get_db()
    uid = current_user["user_id"]
    now = datetime.now(timezone.utc).isoformat()

    resume_id = "sample-" + uuid.uuid4().hex[:8]
    resume_item = {
        "PK": f"USER#{uid}",
        "SK": f"RESUME#{resume_id}",
        "id": resume_id,
        "filename": SAMPLE_CANDIDATE_RESUME["filename"],
        "storage_key": "",
        "is_sample": True,
        "confirmed": True,
        "summary": "SAMPLE DATA: Fictional CS senior targeting Junior Backend Developer.",
        "skills": SAMPLE_CANDIDATE_RESUME["skills"],
        "education": SAMPLE_CANDIDATE_RESUME["education"],
        "experience": SAMPLE_CANDIDATE_RESUME["experience"],
        "projects": SAMPLE_CANDIDATE_RESUME["projects"],
        "certifications": SAMPLE_CANDIDATE_RESUME["certifications"],
        "created_at": now,
    }
    db.put_item(resume_item, user_id=uid)

    for s in SAMPLE_CANDIDATE_RESUME["skills"]:
        norm = normalize_skill(s["name"])
        db.put_item(
            {
                "PK": f"USER#{uid}",
                "SK": f"USERSKILL#{norm.lower()}",
                "name": norm,
                "category": s["category"],
                "proficiency": s["proficiency"],
                "evidence_status": s["evidence_status"],
                "evidence_source": "sample_resume",
                "is_sample": True,
                "updated_at": now,
            },
            user_id=uid,
        )

    job_id = "sample-" + uuid.uuid4().hex[:8]
    job_item = {
        "PK": f"USER#{uid}",
        "SK": f"JOB#{job_id}",
        "id": job_id,
        "title": SAMPLE_JOB["title"],
        "company": SAMPLE_JOB["company"],
        "description": SAMPLE_JOB["description"],
        "requirements": SAMPLE_JOB["requirements"],
        "is_sample": True,
        "created_at": now,
    }
    db.put_item(job_item, user_id=uid)

    extra_job_ids = []
    for extra in SAMPLE_EXTRA_JOBS:
        eid = "sample-" + uuid.uuid4().hex[:8]
        db.put_item(
            {
                "PK": f"USER#{uid}",
                "SK": f"JOB#{eid}",
                "id": eid,
                "title": extra["title"],
                "company": extra["company"],
                "description": extra["description"],
                "requirements": extra["requirements"],
                "is_sample": True,
                "created_at": now,
            },
            user_id=uid,
        )
        extra_job_ids.append(eid)

    return {
        "message": "Sample data loaded (clearly labeled as sample).",
        "resume_id": resume_id,
        "job_id": job_id,
        "extra_job_ids": extra_job_ids,
        "is_sample": True,
    }
