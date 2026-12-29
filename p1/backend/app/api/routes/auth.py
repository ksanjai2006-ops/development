from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.core.database import get_database
from app.core.security import create_access_token, hash_password, verify_password
from app.models.schemas import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _serialize_user(user_doc: dict) -> UserResponse:
    return UserResponse(
        id=str(user_doc["_id"]),
        full_name=user_doc["full_name"],
        email=user_doc["email"],
        created_at=user_doc["created_at"],
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegisterRequest, db: AsyncIOMotorDatabase = Depends(get_database)):
    """Register a new user account and return a JWT access token."""
    normalized_email = payload.email.lower().strip()
    existing = await db.users.find_one({"email": normalized_email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    now = datetime.now(timezone.utc)
    new_user = {
        "full_name": payload.full_name.strip(),
        "email": normalized_email,
        "hashed_password": hash_password(payload.password),
        "is_active": True,
        "created_at": now,
    }
    result = await db.users.insert_one(new_user)
    new_user["_id"] = result.inserted_id

    token = create_access_token(subject=str(result.inserted_id))
    return TokenResponse(access_token=token, user=_serialize_user(new_user))


@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLoginRequest, db: AsyncIOMotorDatabase = Depends(get_database)):
    """Authenticate an existing user with email and password."""
    normalized_email = payload.email.lower().strip()
    user = await db.users.find_one({"email": normalized_email, "is_active": True})
    if not user or not verify_password(payload.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    token = create_access_token(subject=str(user["_id"]))
    return TokenResponse(access_token=token, user=_serialize_user(user))


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    """Return the currently authenticated user's profile."""
    return _serialize_user(current_user)

