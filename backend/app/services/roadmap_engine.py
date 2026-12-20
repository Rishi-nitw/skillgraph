from typing import Any, Dict, List
import math
from app.services.gap_engine import estimate_study_hours
from app.services.skills import PREREQUISITE_SEED, get_skill_resources, normalize_skill


PHASES = ["Foundation", "Core", "Role-specific", "Project", "Assessment/Interview Prep"]


def generate_roadmap(
    gap_skills: List[Dict[str, Any]],
    hours_per_week: int = 8,
    role: str = "Target Role",
) -> Dict[str, Any]:
    """
    Deterministic priority-ordered roadmap sized to the user's weekly study hours.
    Ordered by importance * gap * prerequisite order.
    """
    actionable = [s for s in gap_skills if s.get("status") != "strong"]
    if not actionable:
        actionable = gap_skills[:3]

    # Sort by prerequisite count (fewer prereqs first), then highest priority_score
    def sort_key(s: Dict[str, Any]):
        name = normalize_skill(s["skill"])
        prereq_count = len(PREREQUISITE_SEED.get(name, []))
        return (0 if s.get("importance") == "must_have" else 1, prereq_count, -float(s.get("priority_score", 0)))

    ordered = sorted(actionable, key=sort_key)

    tasks: List[Dict[str, Any]] = []
    total_hours = 0
    for idx, s in enumerate(ordered):
        skill = normalize_skill(s["skill"])
        gap = float(s.get("gap", 1.0))
        est_hours = estimate_study_hours(gap, s.get("importance", "must_have"))
        if idx == 0 or s.get("category") in ("Language", "Data", "Engineering") and len(PREREQUISITE_SEED.get(skill, [])) == 0:
            phase = "Foundation"
        elif s.get("importance") == "must_have":
            phase = "Core"
        else:
            phase = "Role-specific"

        tasks.append(
            {
                "id": f"task-{idx + 1}",
                "phase": phase,
                "skill": skill,
                "title": f"Build proficiency in {skill}",
                "reason": s.get("reason") or f"Closes a {gap:.1f}-level gap for {role} ({s.get('importance', 'must_have').replace('_', ' ')}).",
                "prerequisites": PREREQUISITE_SEED.get(skill, []),
                "duration_hours": est_hours,
                "objectives": [
                    f"Understand core concepts and trade-offs of {skill}.",
                    f"Apply {skill} in a small, runnable exercise.",
                    f"Document evidence in a public GitHub repo or pass a verification quiz.",
                ],
                "exercises": [f"Follow the official {skill} getting-started guide and build a minimal working example."],
                "completion_criteria": f"Complete a hands-on {skill} deliverable or pass the SkillGraph assessment.",
                "deliverable": f"Working {skill} example committed to GitHub with README notes.",
                "resources": get_skill_resources(skill),
                "status": "not_started",
                "notes": "",
            }
        )
        total_hours += est_hours

    # Add capstone project & assessment prep tasks
    tasks.append(
        {
            "id": f"task-{len(tasks) + 1}",
            "phase": "Project",
            "skill": "Portfolio Capstone",
            "title": f"Ship a {role} proof project",
            "reason": "Converts claimed resume keywords into demonstrated GitHub evidence.",
            "prerequisites": [t["skill"] for t in tasks[:3]],
            "duration_hours": 10,
            "objectives": ["Implement end-to-end API/service", "Add tests and Dockerfile", "Publish clear README"],
            "exercises": ["Use AI Project Architect to generate a tailored project blueprint."],
            "completion_criteria": "Public GitHub repo analyzed with SkillGraph GitHub Evidence Analyzer.",
            "deliverable": "Deployed URL + public GitHub repository.",
            "resources": [],
            "status": "not_started",
            "notes": "",
        }
    )
    total_hours += 10

    tasks.append(
        {
            "id": f"task-{len(tasks) + 1}",
            "phase": "Assessment/Interview Prep",
            "skill": "Verification",
            "title": "Verify must-have skills with assessments",
            "reason": "Passing an assessment upgrades skills to Verified (1.0 evidence multiplier).",
            "prerequisites": ["Portfolio Capstone"],
            "duration_hours": 4,
            "objectives": ["Complete must-have skill quiz", "Review explanations for missed items", "Update readiness score"],
            "exercises": ["Take the SkillGraph assessment quiz and revisit weak areas."],
            "completion_criteria": "Score >= 70% on assessment quiz.",
            "deliverable": "Verified skill badges on your SkillGraph dashboard.",
            "resources": [],
            "status": "not_started",
            "notes": "",
        }
    )
    total_hours += 4

    estimated_weeks = max(1, math.ceil(total_hours / max(1, hours_per_week)))
    return {
        "role": role,
        "hours_per_week": hours_per_week,
        "total_hours": total_hours,
        "estimated_weeks": estimated_weeks,
        "completion_pct": 0.0,
        "tasks": tasks,
    }
