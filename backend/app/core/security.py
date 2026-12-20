import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_access_token(user_id: str, email: str) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": user_id,
        "email": email,
        "iat": datetime.now(timezone.utc),
        "exp": expire,
    }
    return jwt.encode(payload, settings.app_secret_key, algorithm="HS256")


def decode_token(token: str) -> Dict[str, Any]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.app_secret_key, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Dict[str, str]:
    settings = get_settings()
    if not credentials or not credentials.credentials:
        if settings.auth_mode == "local":
            from datetime import datetime, timezone
            from app.services.db import get_db

            guest_id = "demo-guest"
            guest_email = "guest@skillgraph.local"
            db = get_db()
            if not db.get_item(f"USER#{guest_id}", "PROFILE", user_id=guest_id):
                now = datetime.now(timezone.utc).isoformat()
                db.put_item(
                    {
                        "PK": f"USER#{guest_id}",
                        "SK": "PROFILE",
                        "GSI1PK": f"EMAIL#{guest_email}",
                        "GSI1SK": f"USER#{guest_id}",
                        "user_id": guest_id,
                        "email": guest_email,
                        "full_name": "SkillGraph Guest",
                        "target_role": "Junior Backend Developer",
                        "hours_per_week": 8,
                        "experience_level": "student",
                        "bio": "",
                        "onboarding_complete": True,
                        "created_at": now,
                        "updated_at": now,
                    },
                    user_id=guest_id,
                )
            request.state.user_id = guest_id
            return {"user_id": guest_id, "email": guest_email}
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

    token = credentials.credentials
    payload = decode_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")

    request.state.user_id = user_id
    return {"user_id": user_id, "email": payload.get("email", "")}


# PII stripping before sending resume text to Bedrock
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)?\d{3}[\s.-]?\d{4}")
ADDRESS_RE = re.compile(r"(?i)\b\d{1,5}\s+(?:[A-Za-z0-9]+\s){1,4}(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln)\b.*")


def strip_pii(text: str) -> str:
    """Remove email addresses, phone numbers, and street addresses before sending text to an LLM."""
    cleaned = EMAIL_RE.sub("[EMAIL_REDACTED]", text)
    cleaned = PHONE_RE.sub("[PHONE_REDACTED]", cleaned)
    cleaned = ADDRESS_RE.sub("[ADDRESS_REDACTED]", cleaned)
    return cleaned
