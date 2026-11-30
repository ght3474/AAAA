"""Initial API foundation; see README before deploying."""
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./novin.db')
SECRET = os.getenv('NOVIN_SECRET', '')
if len(SECRET) < 32:
    raise RuntimeError('Set NOVIN_SECRET to a random value of at least 32 characters')
engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False} if DATABASE_URL.startswith('sqlite') else {})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
passwords = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(20), default='analyst')
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)

class CreateUser(Credentials):
    role: str = Field(default='analyst', pattern='^(admin|analyst)$')
    password: str = Field(min_length=12, max_length=128)

app = FastAPI(title='NOVIN INTELLIGENCE API', version='0.1.0')

def db():
    with SessionLocal() as session:
        yield session

def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), session: Session = Depends(db)):
    error = HTTPException(status_code=401, detail='Invalid or expired credentials', headers={'WWW-Authenticate': 'Bearer'})
    if not credentials:
        raise error
    try:
        payload = jwt.decode(credentials.credentials, SECRET, algorithms=['HS256'], options={'require': ['sub', 'exp', 'iat']})
        user_id = int(payload['sub'])
    except (jwt.PyJWTError, ValueError, TypeError):
        raise error
    user = session.get(User, user_id)
    if not user or not user.active:
        raise error
    return user

def admin(user: User = Depends(current_user)):
    if user.role != 'admin':
        raise HTTPException(status_code=403, detail='Administrator required')
    return user

@app.get('/health')
def health():
    return {'status': 'ok'}

@app.post('/auth/login')
def login(body: Credentials, session: Session = Depends(db)):
    user = session.scalar(select(User).where(User.username == body.username))
    if not user or not user.active or not passwords.verify(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail='Invalid credentials')
    now = datetime.now(timezone.utc)
    token = jwt.encode({'sub': str(user.id), 'iat': now, 'exp': now + timedelta(minutes=30)}, SECRET, algorithm='HS256')
    return {'access_token': token, 'token_type': 'bearer'}

@app.get('/auth/me')
def me(user: User = Depends(current_user)):
    return {'id': user.id, 'username': user.username, 'role': user.role}

@app.post('/users', status_code=status.HTTP_201_CREATED)
def create_user(body: CreateUser, session: Session = Depends(db), _: User = Depends(admin)):
    from sqlalchemy.exc import IntegrityError
    user = User(username=body.username, password_hash=passwords.hash(body.password), role=body.role)
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail='Username already exists')
    return {'id': user.id, 'username': user.username, 'role': user.role}

@app.get('/users')
def list_users(session: Session = Depends(db), _: User = Depends(admin)):
    return [{'id': u.id, 'username': u.username, 'role': u.role, 'active': u.active} for u in session.scalars(select(User).order_by(User.id)).all()]
