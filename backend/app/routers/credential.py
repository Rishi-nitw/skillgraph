from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException

from app.config import SCORING_METHODOLOGY
from app.core.rate_limit import rate_limiter
from app.core.security import get_current_user
from app.services.db import get_db
from app.services.signing import sign_payload, verify_payload

router = APIRouter(prefix="/api/credential", tags=["credential"])


@router.post("/create")
def create_credential(current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    profile = db.get_item(f"USER#{uid}", "PROFILE", user_id=uid) or {}
    user_skills = db.query_by_prefix(f"USER#{uid}", "USERSKILL#", user_id=uid)
    analyses = db.query_by_prefix(f"USER#{uid}", "ANALYSIS#", user_id=uid)
    analyses.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    latest_score = float(analyses[0].get("readiness_score", 0.0)) if analyses else 0.0

    # Only Demonstrated and Verified skills (never Claimed, never PII)
    proven_skills = [
        {
            "name": s.get("name", ""),
            "evidence_status": s.get("evidence_status", ""),
            "evidence_source": s.get("evidence_source", ""),
            "proficiency": float(s.get("proficiency", 0.0)),
        }
        for s in user_skills
        if s.get("evidence_status") in ("demonstrated", "verified")
    ]
    proven_skills.sort(key=lambda x: x["name"])

    cred_id = uuid.uuid4().hex[:16]
    issued_at = datetime.now(timezone.utc).isoformat()
    payload = {
        "credential_id": cred_id,
        "display_name": profile.get("full_name") or "SkillGraph Learner",
        "skills": proven_skills,
        "readiness_score": latest_score,
        "issued_at": issued_at,
        "methodology_version": SCORING_METHODOLOGY["version"],
    }
    signature, algorithm = sign_payload(payload)

    record = {
        "PK": f"USER#{uid}",
        "SK": f"CREDENTIAL#{cred_id}",
        "GSI1PK": f"CRED#{cred_id}",
        "GSI1SK": f"CRED#{cred_id}",
        "credential_id": cred_id,
        "owner_id": uid,
        "payload": payload,
        "signature": signature,
        "algorithm": algorithm,
        "revoked": False,
        "created_at": issued_at,
    }
    db.put_item(record, user_id=uid)
    return {
        "credential_id": cred_id,
        "public_path": f"/c/{cred_id}",
        "payload": payload,
        "signature": signature,
        "algorithm": algorithm,
    }


@router.get("/public/{credential_id}")
def get_public_credential(credential_id: str):
    rate_limiter.check_rate_limit(f"public:{credential_id}", "credential")
    matches = get_db().query_gsi1(f"CRED#{credential_id}")
    if not matches:
        raise HTTPException(status_code=404, detail="Credential not found.")
    rec = matches[0]
    if rec.get("revoked"):
        raise HTTPException(status_code=410, detail="This credential has been revoked by its owner.")
    payload = rec.get("payload", {})
    signature = rec.get("signature", "")
    algorithm = rec.get("algorithm", "HMAC_SHA256")
    valid = verify_payload(payload, signature, algorithm)
    return {
        "credential_id": credential_id,
        "payload": payload,
        "signature": signature,
        "algorithm": algorithm,
        "signature_valid": valid,
    }


@router.post("/{credential_id}/revoke")
def revoke_credential(credential_id: str, current_user: dict = Depends(get_current_user)):
    uid = current_user["user_id"]
    db = get_db()
    rec = db.get_item(f"USER#{uid}", f"CREDENTIAL#{credential_id}", user_id=uid)
    if not rec:
        raise HTTPException(status_code=404, detail="Credential not found.")
    rec["revoked"] = True
    rec["revoked_at"] = datetime.now(timezone.utc).isoformat()
    db.put_item(rec, user_id=uid)
    return {"credential_id": credential_id, "revoked": True}
