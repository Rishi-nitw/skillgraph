from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.config import get_settings
from app.core.security import get_current_user
from app.schemas import ResumeConfirmRequest
from app.services.ai import get_ai
from app.services.db import get_db
from app.services.resume_parser import extract_text_from_file, validate_upload
from app.services.skills import normalize_skill
from app.services.storage import get_storage

router = APIRouter(prefix="/api/resume", tags=["resume"])


@router.post("/upload")
async def upload_resume(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    settings = get_settings()
    uid = current_user["user_id"]
    content = await file.read()
    ext = validate_upload(file.filename or "resume.txt", content, max_mb=settings.max_upload_mb)
    text = extract_text_from_file(file.filename or f"resume{ext}", content)
    if not text:
        raise HTTPException(status_code=400, detail="Could not extract readable text from file.")

    resume_id = uuid.uuid4().hex[:12]
    storage_key = f"users/{uid}/resumes/{resume_id}{ext}"
    storage = get_storage()
    storage.put_bytes(storage_key, content, file.content_type or "application/octet-stream", user_id=uid)

    ai = get_ai()
    extracted = ai.extract_resume(text, user_id=uid)
    now = datetime.now(timezone.utc).isoformat()

    item = {
        "PK": f"USER#{uid}",
        "SK": f"RESUME#{resume_id}",
        "id": resume_id,
        "filename": file.filename,
        "storage_key": storage_key,
        "is_sample": False,
        "confirmed": False,
        "summary": extracted.summary,
        "skills": [s.model_dump() for s in extracted.skills],
        "education": extracted.education,
        "experience": extracted.experience,
        "projects": extracted.projects,
        "certifications": extracted.certifications,
        "created_at": now,
    }
    get_db().put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.get("")
def list_resumes(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    items = get_db().query_by_prefix(f"USER#{uid}", "RESUME#", user_id=uid)
    return [{k: v for k, v in i.items() if k not in ("PK", "SK")} for i in items]


@router.get("/{resume_id}")
def get_resume(resume_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    item = get_db().get_item(f"USER#{uid}", f"RESUME#{resume_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Resume not found.")
    result = {k: v for k, v in item.items() if k not in ("PK", "SK")}
    if item.get("storage_key"):
        result["download_url"] = get_storage().get_presigned_url(item["storage_key"], user_id=uid)
    return result


@router.post("/{resume_id}/confirm")
def confirm_resume(resume_id: str, payload: ResumeConfirmRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    item = db.get_item(f"USER#{uid}", f"RESUME#{resume_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Resume not found.")

    now = datetime.now(timezone.utc).isoformat()
    cleaned_skills = []
    for s in payload.skills:
        norm = normalize_skill(s.name)
        if not norm:
            continue
        sd = s.model_dump()
        sd["name"] = norm
        # Resume keyword alone is strictly capped at claimed
        if sd["evidence_source"] in ("resume_text", "sample_resume"):
            sd["evidence_status"] = "claimed"
            sd["proficiency"] = min(float(sd["proficiency"]), 2.0)
        cleaned_skills.append(sd)

        # Save to user's skill inventory without downgrading verified/demonstrated skills
        existing = db.get_item(f"USER#{uid}", f"USERSKILL#{norm.lower()}", user_id=uid)
        if existing and existing.get("evidence_status") in ("demonstrated", "verified"):
            continue
        db.put_item(
            {
                "PK": f"USER#{uid}",
                "SK": f"USERSKILL#{norm.lower()}",
                "name": norm,
                "category": sd["category"],
                "proficiency": sd["proficiency"],
                "evidence_status": sd["evidence_status"],
                "evidence_source": sd["evidence_source"],
                "updated_at": now,
            },
            user_id=uid,
        )

    item["skills"] = cleaned_skills
    item["education"] = payload.education
    item["experience"] = payload.experience
    item["projects"] = payload.projects
    item["certifications"] = payload.certifications
    item["confirmed"] = True
    item["updated_at"] = now
    db.put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.delete("/{resume_id}")
def delete_resume(resume_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    item = db.get_item(f"USER#{uid}", f"RESUME#{resume_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Resume not found.")
    if item.get("storage_key"):
        get_storage().delete(item["storage_key"], user_id=uid)
    db.delete_item(f"USER#{uid}", f"RESUME#{resume_id}", user_id=uid)
    return {"deleted": True, "id": resume_id}
