from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.schemas import ProjectGenerateRequest, ProjectUpdateRequest
from app.services.ai import get_ai
from app.services.db import get_db

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("/generate")
def generate_projects(payload: ProjectGenerateRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    analysis = db.get_item(f"USER#{uid}", f"ANALYSIS#{payload.analysis_id}", user_id=uid)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    missing = [s["skill"] for s in analysis.get("skills", []) if s.get("status") in ("missing", "partial", "needs_verification")]
    generated = get_ai().generate_projects(
        role=analysis.get("job_title", "Backend Developer"),
        missing_skills=missing,
        difficulty=payload.difficulty,
        count=payload.count,
        user_id=uid,
    )
    now = datetime.now(timezone.utc).isoformat()
    saved = []
    for p in generated:
        pid = uuid.uuid4().hex[:12]
        item = {
            "PK": f"USER#{uid}",
            "SK": f"PROJECT#{pid}",
            "id": pid,
            "analysis_id": payload.analysis_id,
            "status": "planned",
            "repo_url": "",
            "deployed_url": "",
            "completed_milestones": [],
            "notes": "",
            "created_at": now,
            **p,
        }
        db.put_item(item, user_id=uid)
        saved.append({k: v for k, v in item.items() if k not in ("PK", "SK")})
    return saved


@router.get("")
def list_projects(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    items = get_db().query_by_prefix(f"USER#{uid}", "PROJECT#", user_id=uid)
    items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return [{k: v for k, v in i.items() if k not in ("PK", "SK")} for i in items]


@router.get("/{project_id}")
def get_project(project_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    item = get_db().get_item(f"USER#{uid}", f"PROJECT#{project_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Project not found.")
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.put("/{project_id}")
def update_project(project_id: str, payload: ProjectUpdateRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    item = db.get_item(f"USER#{uid}", f"PROJECT#{project_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Project not found.")
    updates = payload.model_dump(exclude_none=True)
    item.update(updates)
    item["updated_at"] = datetime.now(timezone.utc).isoformat()
    db.put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}
