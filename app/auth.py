import os
from datetime import datetime, timedelta
from typing import Optional
from dotenv import load_dotenv
from fastapi import Request, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "cogniretain_secret_key_super_secure_2026_bismillah")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 1440))

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        # Fallback for legacy bcrypt hashes stored in database
        try:
            import bcrypt
            return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
        except Exception:
            return False

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user_from_request(
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    # Check authorization header first, then cookie 'access_token'
    token = None
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
    if not token:
        token = request.cookies.get("access_token")

    if not token:
        request.state.auth_reason = "login_required"
        return None

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            request.state.auth_reason = "session_expired"
            return None
    except jwt.ExpiredSignatureError:
        request.state.auth_reason = "session_expired"
        return None
    except (JWTError, Exception):
        request.state.auth_reason = "session_expired"
        return None

    from sqlalchemy.orm import selectinload
    from app.models import Perkuliahan
    try:
        stmt = select(User).where(User.id == user_id).options(
            selectinload(User.perkuliahan_assigned).selectinload(Perkuliahan.mata_kuliah),
            selectinload(User.perkuliahan_assigned).selectinload(Perkuliahan.kelas),
            selectinload(User.perkuliahan_assigned).selectinload(Perkuliahan.modules)
        )
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
    except Exception as e:
        print(f"[Auth DB Warning] Could not eager-load user relations ({e}), falling back to simple user query.")
        stmt_simple = select(User).where(User.id == user_id)
        result = await db.execute(stmt_simple)
        user = result.scalar_one_or_none()
    if not user:
        request.state.auth_reason = "session_expired"
        return None

    request.state.auth_reason = None
    return user

async def get_current_active_user(
    request: Request,
    user: Optional[User] = Depends(get_current_user_from_request)
) -> User:
    if not user:
        reason = getattr(request.state, "auth_reason", "login_required")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=reason,
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

def require_role(roles: list[str]):
    async def role_checker(user: User = Depends(get_current_active_user)) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: User role '{user.role}' is not in required roles {roles}."
            )
        return user
    return role_checker
