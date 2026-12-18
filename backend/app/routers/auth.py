from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.schemas import AuthResponse, LoginRequest, RegisterRequest
from app.services.db import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    db = get_db()
    email = payload.email.strip().lower()
    existing = db.query_gsi1(f"EMAIL#{email}")
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    profile = {
        "PK": f"USER#{user_id}",
        "SK": "PROFILE",
        "GSI1PK": f"EMAIL#{email}",
        "GSI1SK": f"USER#{user_id}",
        "user_id": user_id,
        "email": email,
        "full_name": payload.full_name.strip(),
        "password_hash": hash_password(payload.password),
        "target_role": "Junior Backend Developer",
        "hours_per_week": 8,
        "experience_level": "student",
        "bio": "",
        "onboarding_complete": False,
        "created_at": now,
        "updated_at": now,
    }
    db.put_item(profile, user_id=user_id)
    token = create_access_token(user_id, email)
    safe_user = {k: v for k, v in profile.items() if k not in ("password_hash", "PK", "SK", "GSI1PK", "GSI1SK")}
    return AuthResponse(access_token=token, user=safe_user)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest):
    db = get_db()
    email = payload.email.strip().lower()
    matches = db.query_gsi1(f"EMAIL#{email}")
    if not matches:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    user = matches[0]
    if not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    token = create_access_token(user["user_id"], email)
    safe_user = {k: v for k, v in user.items() if k not in ("password_hash", "PK", "SK", "GSI1PK", "GSI1SK")}
    return AuthResponse(access_token=token, user=safe_user)


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    db = get_db()
    profile = db.get_item(f"USER#{current_user['user_id']}", "PROFILE", user_id=current_user["user_id"])
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User profile not found.")
    return {k: v for k, v in profile.items() if k not in ("password_hash", "PK", "SK", "GSI1PK", "GSI1SK")}
