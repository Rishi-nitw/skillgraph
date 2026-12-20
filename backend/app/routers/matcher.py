from collections import defaultdict
from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.services.db import get_db
from app.services.gap_engine import compute_gap_analysis, compute_skill_roi

router = APIRouter(prefix="/api/matcher", tags=["matcher"])


@router.get("/rank")
def rank_roles(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    user_skills = db.query_by_prefix(f"USER#{uid}", "USERSKILL#", user_id=uid)
    jobs = db.query_by_prefix(f"USER#{uid}", "JOB#", user_id=uid)

    if not jobs:
        return {
            "message": "No saved jobs yet. Add jobs or load sample data to compare roles.",
            "best_fit_job_id": None,
            "jobs": [],
            "unlock_skills": [],
        }

    ranked = []
    skill_unlock = defaultdict(lambda: {"jobs_count": 0, "total_delta": 0.0, "non_strong_jobs": 0})

    for job in jobs:
        analysis = compute_gap_analysis(user_skills, job.get("requirements", []))
        roi_rows = compute_skill_roi(analysis["skills"], analysis["total_weighted_possible"])
        top_missing = [
            s["skill"]
            for s in analysis["skills"]
            if s["status"] in ("missing", "needs_verification", "partial")
        ][:3]
        ranked.append(
            {
                "job_id": job["id"],
                "title": job.get("title", "Target Role"),
                "company": job.get("company", ""),
                "is_sample": job.get("is_sample", False),
                "readiness_score": analysis["readiness_score"],
                "counts": analysis["counts"],
                "top_missing": top_missing,
            }
        )
        for row in roi_rows:
            name = row["skill"]
            skill_unlock[name]["jobs_count"] += 1
            if row["status"] != "strong":
                skill_unlock[name]["non_strong_jobs"] += 1
                skill_unlock[name]["total_delta"] += row["delta_verified"]

    ranked.sort(key=lambda x: (-x["readiness_score"], x["title"]))
    best_fit_job_id = ranked[0]["job_id"] if ranked else None

    unlock_skills = [
        {
            "skill": skill,
            "jobs_helped": data["non_strong_jobs"],
            "total_jobs": len(jobs),
            "total_delta": round(data["total_delta"], 1),
        }
        for skill, data in skill_unlock.items()
        if data["non_strong_jobs"] >= (2 if len(jobs) >= 2 else 1)
    ]
    unlock_skills.sort(key=lambda x: (-x["total_delta"], -x["jobs_helped"], x["skill"]))

    return {
        "message": f"Ranked {len(ranked)} target role(s) against your current skills.",
        "best_fit_job_id": best_fit_job_id,
        "jobs": ranked,
        "unlock_skills": unlock_skills[:5],
    }
