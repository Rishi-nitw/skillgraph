from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.schemas import GitHubAnalyzeRequest
from app.services.db import get_db
from app.services.github_analyzer import analyze_github_repo
from app.services.skills import get_skill_category, normalize_skill

router = APIRouter(prefix="/api/github", tags=["github"])


@router.post("/analyze")
async def analyze_repo(payload: GitHubAnalyzeRequest, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    try:
        report = await analyze_github_repo(payload.repo_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"GitHub inspection failed: {exc}")

    db = get_db()
    now = datetime.now(timezone.utc).isoformat()
    # Upgrade detected skills to Demonstrated (never downgrade Verified)
    for skill in report.get("skills_upgraded_to_demonstrated", []):
        norm = normalize_skill(skill)
        sk = f"USERSKILL#{norm.lower()}"
        existing = db.get_item(f"USER#{uid}", sk, user_id=uid)
        if existing and existing.get("evidence_status") == "verified":
            continue
        item = existing or {
            "PK": f"USER#{uid}",
            "SK": sk,
            "name": norm,
            "category": get_skill_category(norm),
        }
        item["proficiency"] = max(float(item.get("proficiency", 1.5)), 2.8)
        item["evidence_status"] = "demonstrated"
        item["evidence_source"] = f"github:{report['owner']}/{report['repo']}"
        item["updated_at"] = now
        db.put_item(item, user_id=uid)

    ev_id = uuid.uuid4().hex[:12]
    record = {
        "PK": f"USER#{uid}",
        "SK": f"GITHUB#{ev_id}",
        "id": ev_id,
        "created_at": now,
        **report,
    }
    db.put_item(record, user_id=uid)
    return {k: v for k, v in record.items() if k not in ("PK", "SK")}


@router.get("/history")
def list_github_analyses(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    items = get_db().query_by_prefix(f"USER#{uid}", "GITHUB#", user_id=uid)
    items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return [{k: v for k, v in i.items() if k not in ("PK", "SK")} for i in items]
