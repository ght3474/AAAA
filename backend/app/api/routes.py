from datetime import datetime, timedelta, timezone
import hashlib
import secrets
import time
import uuid
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from backend.app.core.database import db
from backend.app.core.security import DUMMY_HASH, SECRET, admin, current_user, passwords
from backend.app.core.rate_limit import DisabledRateLimiter, get_rate_limiter
from redis.exceptions import RedisError
from backend.app.models import AuthSession, UsedRefreshToken, User

router = APIRouter()

class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)

class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20, max_length=256)

class CreateUser(Credentials):
    role: str = Field(default='analyst', pattern='^(admin|analyst)$')
    password: str = Field(min_length=12, max_length=128)

@router.get('/health')
def health():
    return {'status': 'ok'}

@router.get('/ready')
def readiness(session: Session = Depends(db), limiter = Depends(get_rate_limiter)):
    """Check the configured database and, when enabled, Redis connectivity."""
    try:
        session.execute(text('SELECT 1'))
        redis_status = 'disabled'
        if not isinstance(limiter, DisabledRateLimiter):
            limiter.redis.ping()
            redis_status = 'ok'
    except (SQLAlchemyError, RedisError):
        raise HTTPException(status_code=503, detail='Dependency unavailable')
    return {'database': 'ok', 'redis_rate_limiter': redis_status}

@router.post('/auth/login')
def login(body: Credentials, request: Request, session: Session = Depends(db), limiter = Depends(get_rate_limiter)):
    limiter.login(request, body.username)
    user = session.scalar(select(User).where(User.username == body.username))
    valid_password = passwords.verify(body.password, user.password_hash if user else DUMMY_HASH)
    if not user or not user.active or not valid_password:
        raise HTTPException(status_code=401, detail='Invalid credentials')
    now = int(time.time())
    refresh = secrets.token_urlsafe(48)
    login_session = AuthSession(id=str(uuid.uuid4()), user_id=user.id, refresh_hash=hash_refresh(refresh), expires_at=now + 7 * 86400, revoked=False)
    session.add(login_session)
    session.commit()
    return issue_tokens(user.id, login_session.id, refresh)

def hash_refresh(value: str) -> str:
    return hashlib.sha256(value.encode('utf-8')).hexdigest()

def issue_tokens(user_id: int, session_id: str, refresh: str):
    now = datetime.now(timezone.utc)
    token = jwt.encode({'sub': str(user_id), 'sid': session_id, 'iat': now, 'exp': now + timedelta(minutes=30)}, SECRET, algorithm='HS256')
    return {'access_token': token, 'refresh_token': refresh, 'token_type': 'bearer', 'expires_in': 1800}

def reject_refresh_replay(session: Session, old_hash: str):
    """Revoke only the family which previously consumed this token, if known."""
    used = session.get(UsedRefreshToken, old_hash)
    if used:
        session.execute(update(AuthSession).where(AuthSession.id == used.session_id).values(revoked=True))
        session.commit()
    raise HTTPException(status_code=401, detail='Invalid or expired refresh token')

@router.post('/auth/refresh')
def refresh_token(body: RefreshRequest, request: Request, session: Session = Depends(db), limiter = Depends(get_rate_limiter)):
    limiter.refresh(request)
    old_hash = hash_refresh(body.refresh_token)
    login_session = session.scalar(select(AuthSession).where(AuthSession.refresh_hash == old_hash))
    now = int(time.time())
    if not login_session:
        reject_refresh_replay(session, old_hash)
    if login_session.revoked or login_session.expires_at <= now:
        raise HTTPException(status_code=401, detail='Invalid or expired refresh token')
    user = session.get(User, login_session.user_id)
    if not user or not user.active:
        raise HTTPException(status_code=401, detail='Invalid or expired refresh token')
    new_refresh = secrets.token_urlsafe(48)
    session_id, user_id = login_session.id, user.id
    # The compare-and-swap and historical hash are committed in one transaction.
    result = session.execute(update(AuthSession).where(
        AuthSession.id == session_id, AuthSession.refresh_hash == old_hash,
        AuthSession.revoked.is_(False), AuthSession.expires_at > now
    ).values(refresh_hash=hash_refresh(new_refresh)))
    if result.rowcount != 1:
        session.rollback()
        # A competing rotation may have committed while this request waited.
        reject_refresh_replay(session, old_hash)
    session.add(UsedRefreshToken(token_hash=old_hash, session_id=session_id))
    session.commit()
    return issue_tokens(user_id, session_id, new_refresh)

@router.post('/auth/logout', status_code=204)
def logout(body: RefreshRequest, session: Session = Depends(db)):
    # Idempotent: do not disclose whether a session exists.
    session.execute(update(AuthSession).where(AuthSession.refresh_hash == hash_refresh(body.refresh_token)).values(revoked=True))
    session.commit()


@router.get('/auth/sessions')
def list_sessions(user: User = Depends(current_user), session: Session = Depends(db)):
    """List only the authenticated user's sessions; no credentials are returned."""
    sessions = session.scalars(select(AuthSession).where(AuthSession.user_id == user.id).order_by(AuthSession.expires_at.desc()).limit(100)).all()
    return [{'id': item.id, 'expires_at': item.expires_at, 'revoked': item.revoked} for item in sessions]

@router.delete('/auth/sessions/{session_id}', status_code=204)
def revoke_session(session_id: str, user: User = Depends(current_user), session: Session = Depends(db)):
    result = session.execute(update(AuthSession).where(AuthSession.id == session_id, AuthSession.user_id == user.id).values(revoked=True))
    if result.rowcount != 1:
        session.rollback()
        raise HTTPException(status_code=404, detail='Session not found')
    session.commit()

@router.get('/auth/me')
def me(user: User = Depends(current_user)):
    return {'id': user.id, 'username': user.username, 'role': user.role}

@router.post('/users', status_code=status.HTTP_201_CREATED)
def create_user(body: CreateUser, session: Session = Depends(db), _: User = Depends(admin)):
    user = User(username=body.username, password_hash=passwords.hash(body.password), role=body.role)
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail='Username already exists')
    return {'id': user.id, 'username': user.username, 'role': user.role}

@router.get('/users')
def list_users(session: Session = Depends(db), _: User = Depends(admin)):
    return [{'id': u.id, 'username': u.username, 'role': u.role, 'active': u.active} for u in session.scalars(select(User).order_by(User.id)).all()]
