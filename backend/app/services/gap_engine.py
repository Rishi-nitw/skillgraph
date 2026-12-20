from typing import Any, Dict, List
from app.config import SCORING_METHODOLOGY
from app.services.skills import get_skill_category, normalize_skill


def compute_gap_analysis(
    user_skills: List[Dict[str, Any]],
    job_requirements: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Deterministic, explainable gap analysis and evidence-adjusted readiness indicator.
    LLM never computes scores. This function is pure Python.
    """
    weights = SCORING_METHODOLOGY["importance_weights"]
    multipliers = SCORING_METHODOLOGY["evidence_multipliers"]
    caps = SCORING_METHODOLOGY["proficiency_caps"]
    defaults = SCORING_METHODOLOGY["default_required_proficiency"]

    # Index user skills by normalized lowercase name
    user_map: Dict[str, Dict[str, Any]] = {}
    for s in user_skills:
        norm = normalize_skill(s.get("name", ""))
        if not norm:
            continue
        key = norm.lower()
        status = s.get("evidence_status", "claimed")
        prof = float(s.get("proficiency", 1.0))
        # Enforce evidence-based proficiency caps
        if status == "claimed":
            prof = min(prof, caps["claimed_max"])
        elif status == "demonstrated":
            prof = min(prof, caps["demonstrated_max"])
        else:
            prof = min(prof, caps["verified_max"])
        existing = user_map.get(key)
        if not existing or prof > existing["proficiency"] or multipliers.get(status, 0.4) > multipliers.get(existing["evidence_status"], 0.4):
            user_map[key] = {
                "name": norm,
                "proficiency": prof,
                "evidence_status": status,
                "evidence_source": s.get("evidence_source", "resume_text"),
            }

    results: List[Dict[str, Any]] = []
    total_weighted_possible = 0.0
    total_weighted_earned = 0.0
    counts = {"strong": 0, "partial": 0, "missing": 0, "needs_verification": 0, "optional": 0}

    seen_skills = set()
    for req in job_requirements:
        skill_name = normalize_skill(req.get("skill", ""))
        if not skill_name or skill_name.lower() in seen_skills:
            continue
        seen_skills.add(skill_name.lower())

        importance = req.get("importance", "must_have")
        imp_weight = float(weights.get(importance, 1.0))
        required_prof = float(req.get("expected_proficiency") or defaults.get(importance, 2.0))
        required_prof = max(0.5, min(4.0, required_prof))

        matched = user_map.get(skill_name.lower())
        if matched:
            current_prof = matched["proficiency"]
            ev_status = matched["evidence_status"]
            ev_mult = float(multipliers.get(ev_status, 0.4))
            ev_source = matched["evidence_source"]
        else:
            current_prof = 0.0
            ev_status = "none"
            ev_mult = 0.0
            ev_source = "none"

        gap = round(max(0.0, required_prof - current_prof), 2)
        coverage_ratio = min(1.0, current_prof / required_prof) if required_prof > 0 else 0.0
        effective_coverage = round(coverage_ratio * ev_mult, 4)
        weighted_earned = imp_weight * effective_coverage

        total_weighted_possible += imp_weight
        total_weighted_earned += weighted_earned

        if not matched:
            status_label = "optional" if importance == "nice_to_have" else "missing"
        elif ev_status == "claimed" and current_prof >= required_prof * 0.5:
            status_label = "needs_verification"
        elif gap <= 0.25 and ev_status in ("demonstrated", "verified"):
            status_label = "strong"
        else:
            status_label = "partial"

        counts[status_label] += 1
        priority_score = round(imp_weight * max(gap, 0.25 if status_label == "needs_verification" else 0.0), 2)

        results.append(
            {
                "skill": skill_name,
                "category": get_skill_category(skill_name),
                "importance": importance,
                "importance_weight": imp_weight,
                "required_proficiency": required_prof,
                "current_proficiency": round(current_prof, 2),
                "gap": gap,
                "evidence_status": ev_status,
                "evidence_multiplier": ev_mult,
                "evidence_source": ev_source,
                "coverage_ratio": round(coverage_ratio, 4),
                "effective_coverage": effective_coverage,
                "weighted_contribution": round(weighted_earned, 4),
                "status": status_label,
                "priority_score": priority_score,
                "reason": req.get("reason", ""),
                "source_type": req.get("source_type", "explicit"),
            }
        )

    results.sort(key=lambda x: (-x["priority_score"], -x["importance_weight"], x["skill"]))

    readiness_score = round((total_weighted_earned / total_weighted_possible) * 100.0, 1) if total_weighted_possible > 0 else 0.0

    return {
        "methodology_version": SCORING_METHODOLOGY["version"],
        "formula": "Readiness (%) = sum(importance_weight * min(1, current/required) * evidence_multiplier) / sum(importance_weight) * 100",
        "disclaimer": "This is an explainable, evidence-adjusted skill coverage indicator — NOT a hiring probability or guarantee.",
        "readiness_score": readiness_score,
        "total_weighted_possible": round(total_weighted_possible, 2),
        "total_weighted_earned": round(total_weighted_earned, 2),
        "counts": counts,
        "skills": results,
    }


def estimate_study_hours(gap: float, importance: str = "must_have") -> int:
    """Shared deterministic study-hour estimate used by both Skill ROI and Roadmap."""
    return max(2, int(round(max(float(gap), 1.0) * (4.0 if importance == "must_have" else 2.5))))


def compute_skill_roi(
    analysis_skills: List[Dict[str, Any]],
    total_weighted_possible: float | None = None,
) -> List[Dict[str, Any]]:
    """
    Simulate readiness points gained per skill if upgraded to verified (1.0) or demonstrated (0.8).
    Returns rows sorted by points_per_hour descending.
    """
    if not analysis_skills:
        return []
    total_possible = total_weighted_possible
    if total_possible is None or total_possible <= 0:
        total_possible = sum(float(s.get("importance_weight", 1.0)) for s in analysis_skills)
    if total_possible <= 0:
        return []

    rows: List[Dict[str, Any]] = []
    for s in analysis_skills:
        imp_weight = float(s.get("importance_weight", 1.0))
        old_contrib = float(s.get("weighted_contribution", 0.0))
        importance = s.get("importance", "must_have")
        gap = float(s.get("gap", 0.0))

        # Reaching required proficiency at verified (1.0) vs demonstrated (0.8)
        new_verified = imp_weight * 1.0 * 1.0
        new_demo = imp_weight * 1.0 * float(SCORING_METHODOLOGY["evidence_multipliers"]["demonstrated"])

        delta_verified = max(0.0, ((new_verified - old_contrib) / total_possible) * 100.0)
        delta_demonstrated = max(0.0, ((new_demo - old_contrib) / total_possible) * 100.0)
        est_hours = estimate_study_hours(gap, importance)
        points_per_hour = delta_verified / est_hours if est_hours > 0 else 0.0

        rows.append(
            {
                "skill": s.get("skill"),
                "importance": importance,
                "status": s.get("status", "missing"),
                "delta_verified": round(delta_verified, 2),
                "delta_demonstrated": round(delta_demonstrated, 2),
                "est_hours": est_hours,
                "points_per_hour": round(points_per_hour, 2),
            }
        )

    rows.sort(key=lambda r: (-r["points_per_hour"], -r["delta_verified"], r["skill"] or ""))
    for idx, row in enumerate(rows, start=1):
        row["rank"] = idx
    return rows
