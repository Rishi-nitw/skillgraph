from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user
from app.schemas import JobCreateRequest, JobUpdateRequest
from app.services.ai import get_ai
from app.services.db import get_db

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_job(payload: JobCreateRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    extracted = get_ai().extract_job(payload.title, payload.company, payload.description, user_id=uid)
    job_id = uuid.uuid4().hex[:12]
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "PK": f"USER#{uid}",
        "SK": f"JOB#{job_id}",
        "id": job_id,
        "title": payload.title.strip(),
        "company": payload.company.strip(),
        "description": payload.description,
        "summary": extracted.summary,
        "requirements": [r.model_dump() for r in extracted.requirements],
        "is_sample": payload.is_sample,
        "created_at": now,
    }
    get_db().put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.get("")
def list_jobs(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    items = get_db().query_by_prefix(f"USER#{uid}", "JOB#", user_id=uid)
    return [{k: v for k, v in i.items() if k not in ("PK", "SK")} for i in items]


@router.get("/{job_id}")
def get_job(job_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    item = get_db().get_item(f"USER#{uid}", f"JOB#{job_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Job not found.")
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.put("/{job_id}")
def update_job(job_id: str, payload: JobUpdateRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    item = db.get_item(f"USER#{uid}", f"JOB#{job_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Job not found.")
    if payload.title is not None:
        item["title"] = payload.title
    if payload.company is not None:
        item["company"] = payload.company
    if payload.description is not None:
        item["description"] = payload.description
    if payload.requirements is not None:
        item["requirements"] = [r.model_dump() for r in payload.requirements]
    item["updated_at"] = datetime.now(timezone.utc).isoformat()
    db.put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.delete("/{job_id}")
def delete_job(job_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    if not db.get_item(f"USER#{uid}", f"JOB#{job_id}", user_id=uid):
        raise HTTPException(status_code=404, detail="Job not found.")
    db.delete_item(f"USER#{uid}", f"JOB#{job_id}", user_id=uid)
    return {"deleted": True, "id": job_id}
