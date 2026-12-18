from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.schemas import SkillProgressUpdateRequest
from app.services.ai import get_ai
from app.services.db import get_db
from app.services.graph_engine import build_skill_graph
from app.services.skills import get_skill_category, normalize_skill

router = APIRouter(tags=["skillgraph"])


@router.get("/api/skillgraph/{analysis_id}")
def get_skillgraph(analysis_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    analysis = db.get_item(f"USER#{uid}", f"ANALYSIS#{analysis_id}", user_id=uid)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    skill_names = [s["skill"] for s in analysis.get("skills", [])]
    extra_prereqs = get_ai().suggest_prerequisites(skill_names, user_id=uid)
    graph = build_skill_graph(analysis.get("skills", []), extra_prereqs=extra_prereqs)
    return {
        "analysis_id": analysis_id,
        "job_title": analysis.get("job_title"),
        **graph,
    }


@router.put("/api/skills/{skill_id}/progress")
def update_skill_progress(skill_id: str, payload: SkillProgressUpdateRequest, current_user: dict = Depends(get_current_user)):
    """Enforce evidence rules: cannot manually set demonstrated/verified without repo/quiz evidence."""
    uid = current_user["user_id"]
    db = get_db()
    norm = normalize_skill(skill_id)
    sk = f"USERSKILL#{norm.lower()}"
    existing = db.get_item(f"USER#{uid}", sk, user_id=uid) or {
        "PK": f"USER#{uid}",
        "SK": sk,
        "name": norm,
        "category": get_skill_category(norm),
        "proficiency": 1.0,
        "evidence_status": "claimed",
        "evidence_source": "manual",
    }

    requested = payload.status
    if requested in ("demonstrated", "verified") and existing.get("evidence_status") not in ("demonstrated", "verified"):
        raise HTTPException(
            status_code=400,
            detail="Evidence rule: skills can only be upgraded to Demonstrated via GitHub Evidence Analyzer or to Verified by passing an Assessment quiz.",
        )

    existing["evidence_status"] = requested if requested != "learning" else existing.get("evidence_status", "claimed")
    existing["learning_status"] = requested
    if payload.notes is not None:
        existing["notes"] = payload.notes
    existing["updated_at"] = datetime.now(timezone.utc).isoformat()
    db.put_item(existing, user_id=uid)
    return {k: v for k, v in existing.items() if k not in ("PK", "SK")}
