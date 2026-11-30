import os
import time
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session
from backend.app.core.database import db
from backend.app.models import AuthSession, User

SECRET = os.getenv('NOVIN_SECRET', '')
if len(SECRET) < 32:
    raise RuntimeError('Set NOVIN_SECRET to a random value of at least 32 characters')
passwords = PasswordHash.recommended()
# Equalize the expensive password check for unknown users. This is not rate limiting.
DUMMY_HASH = passwords.hash("not-a-real-user-password")
bearer = HTTPBearer(auto_error=False)

def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), session: Session = Depends(db)):
    error = HTTPException(status_code=401, detail='Invalid or expired credentials', headers={'WWW-Authenticate': 'Bearer'})
    if not credentials:
        raise error
    try:
        payload = jwt.decode(credentials.credentials, SECRET, algorithms=['HS256'], options={'require': ['sub', 'exp', 'iat', 'sid']})
        user_id = int(payload['sub'])
        session_id = payload['sid']
        if not isinstance(session_id, str):
            raise ValueError('Invalid session')
    except (jwt.PyJWTError, ValueError, TypeError):
        raise error
    user = session.get(User, user_id)
    login_session = session.get(AuthSession, session_id)
    if (not user or not user.active or not login_session or login_session.user_id != user_id
            or login_session.revoked or login_session.expires_at <= int(time.time())):
        raise error
    return user

def admin(user: User = Depends(current_user)):
    if user.role != 'admin':
        raise HTTPException(status_code=403, detail='Administrator required')
    return user
