from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.schemas import RoadmapGenerateRequest, RoadmapTaskUpdateRequest
from app.services.db import get_db
from app.services.roadmap_engine import generate_roadmap

router = APIRouter(prefix="/api/roadmap", tags=["roadmap"])


@router.post("/generate")
def create_roadmap(payload: RoadmapGenerateRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    analysis = db.get_item(f"USER#{uid}", f"ANALYSIS#{payload.analysis_id}", user_id=uid)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    profile = db.get_item(f"USER#{uid}", "PROFILE", user_id=uid) or {}
    hours = payload.hours_per_week or int(profile.get("hours_per_week", 8))
    rm = generate_roadmap(analysis.get("skills", []), hours_per_week=hours, role=analysis.get("job_title", "Target Role"))

    roadmap_id = uuid.uuid4().hex[:12]
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "PK": f"USER#{uid}",
        "SK": f"ROADMAP#{roadmap_id}",
        "id": roadmap_id,
        "analysis_id": payload.analysis_id,
        "created_at": now,
        "updated_at": now,
        **rm,
    }
    db.put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.get("")
def list_roadmaps(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    items = get_db().query_by_prefix(f"USER#{uid}", "ROADMAP#", user_id=uid)
    items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return [{k: v for k, v in i.items() if k not in ("PK", "SK")} for i in items]


@router.get("/{roadmap_id}")
def get_roadmap(roadmap_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    item = get_db().get_item(f"USER#{uid}", f"ROADMAP#{roadmap_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Roadmap not found.")
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


@router.put("/{roadmap_id}/tasks/{task_id}")
def update_task(roadmap_id: str, task_id: str, payload: RoadmapTaskUpdateRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    item = db.get_item(f"USER#{uid}", f"ROADMAP#{roadmap_id}", user_id=uid)
    if not item:
        raise HTTPException(status_code=404, detail="Roadmap not found.")

    found = False
    for task in item.get("tasks", []):
        if task["id"] == task_id:
            task["status"] = payload.status
            if payload.notes is not None:
                task["notes"] = payload.notes
            found = True
            break
    if not found:
        raise HTTPException(status_code=404, detail="Task not found.")

    total = len(item.get("tasks", []))
    done = sum(1 for t in item.get("tasks", []) if t["status"] == "completed")
    item["completion_pct"] = round((done / total) * 100.0, 1) if total > 0 else 0.0
    item["updated_at"] = datetime.now(timezone.utc).isoformat()
    db.put_item(item, user_id=uid)
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}
