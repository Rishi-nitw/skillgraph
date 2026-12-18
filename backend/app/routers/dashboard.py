from collections import Counter
from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.services.db import get_db

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def dashboard_summary(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    profile = db.get_item(f"USER#{uid}", "PROFILE", user_id=uid) or {}
    analyses = db.query_by_prefix(f"USER#{uid}", "ANALYSIS#", user_id=uid)
    analyses.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    latest = analyses[0] if analyses else None

    roadmaps = db.query_by_prefix(f"USER#{uid}", "ROADMAP#", user_id=uid)
    roadmaps.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    latest_rm = roadmaps[0] if roadmaps else None

    projects = db.query_by_prefix(f"USER#{uid}", "PROJECT#", user_id=uid)
    assessments = [a for a in db.query_by_prefix(f"USER#{uid}", "ASSESS#", user_id=uid) if a.get("status") == "completed"]
    user_skills = db.query_by_prefix(f"USER#{uid}", "USERSKILL#", user_id=uid)
    github_history = db.query_by_prefix(f"USER#{uid}", "GITHUB#", user_id=uid)

    ev_counts = Counter(s.get("evidence_status", "claimed") for s in user_skills)
    cat_counts = Counter(s.get("category", "General") for s in (latest.get("skills", []) if latest else user_skills))

    return {
        "target_role": (latest.get("job_title") if latest else None) or profile.get("target_role", "Not set"),
        "has_analysis": latest is not None,
        "latest_analysis_id": latest["id"] if latest else None,
        "readiness_score": latest.get("readiness_score", 0.0) if latest else 0.0,
        "methodology_version": latest.get("methodology_version", "1.0") if latest else "1.0",
        "counts": latest.get("counts", {"strong": 0, "partial": 0, "missing": 0, "needs_verification": 0, "optional": 0}) if latest else {"strong": 0, "partial": 0, "missing": 0, "needs_verification": 0, "optional": 0},
        "total_required": len(latest.get("skills", [])) if latest else 0,
        "evidence_breakdown": {
            "claimed": ev_counts.get("claimed", 0),
            "demonstrated": ev_counts.get("demonstrated", 0),
            "verified": ev_counts.get("verified", 0),
        },
        "category_breakdown": [{"category": k, "count": v} for k, v in cat_counts.items()],
        "roadmap_pct": latest_rm.get("completion_pct", 0.0) if latest_rm else 0.0,
        "projects_count": len(projects),
        "github_repos_analyzed": len(github_history),
        "assessments_completed": len(assessments),
        "avg_assessment_score": round(sum(a.get("score_pct", 0) for a in assessments) / len(assessments), 1) if assessments else 0.0,
        "assessment_history": [
            {"id": a["id"], "score_pct": a.get("score_pct", 0), "completed_at": a.get("completed_at")}
            for a in sorted(assessments, key=lambda x: x.get("completed_at", ""))[-8:]
        ],
    }


@router.get("/progress")
def dashboard_progress(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    analyses = db.query_by_prefix(f"USER#{uid}", "ANALYSIS#", user_id=uid)
    analyses.sort(key=lambda x: x.get("created_at", ""))
    return {
        "history": [
            {"date": a.get("created_at", "")[:10], "job_title": a.get("job_title"), "readiness_score": a.get("readiness_score", 0.0)}
            for a in analyses
        ]
    }
