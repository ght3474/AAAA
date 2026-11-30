"""Database primitives shared by the API and migration tooling."""
import os
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

ENVIRONMENT = os.getenv('NOVIN_ENV', 'development').lower()
if ENVIRONMENT not in {'development', 'test', 'production'}:
    raise RuntimeError('NOVIN_ENV must be development, test, or production')
DATABASE_URL = os.getenv('DATABASE_URL', '')
if ENVIRONMENT == 'production':
    if not DATABASE_URL or make_url(DATABASE_URL).get_backend_name() != 'postgresql':
        raise RuntimeError('Production requires an explicit PostgreSQL DATABASE_URL')
elif not DATABASE_URL:
    DATABASE_URL = 'sqlite:///./novin.db'
engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False} if DATABASE_URL.startswith('sqlite') else {})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

def db():
    with SessionLocal() as session:
        yield session
