import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from backend.app.models import AuthSession, BootstrapGuard, UsedRefreshToken, User
from backend.app.core.database import Base
from backend.bootstrap import create_first_admin
from backend.app.services.session_cleanup import cleanup_expired_sessions

@pytest.fixture
def factory(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path / "phase0.db"}', connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    engine.dispose()

def test_bootstrap_concurrent_is_atomic(factory):
    barrier = Barrier(2)
    def create(n):
        barrier.wait()
        try:
            create_first_admin(factory, f'admin{n}', 'admin-password-123')
            return True
        except ValueError:
            return False
    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(create, range(2))) == [False, True]
    with factory() as db:
        assert len(db.scalars(select(User)).all()) == 1
        assert db.get(BootstrapGuard, 1) is not None

def test_bootstrap_rejects_existing_admin(factory):
    with factory() as db:
        db.add(User(username='old', password_hash='hash', role='admin', active=True))
        db.commit()
    with pytest.raises(ValueError):
        create_first_admin(factory, 'new', 'admin-password-123')
    with factory() as db:
        assert db.get(BootstrapGuard, 1) is None
        assert len(db.scalars(select(User)).all()) == 1

def test_cleanup_preserves_unexpired_replay_history(factory):
    with factory() as db:
        db.add(User(id=1, username='u', password_hash='hash', role='analyst', active=True))
        db.add_all([AuthSession(id='old', user_id=1, refresh_hash='a', expires_at=100, revoked=True), AuthSession(id='live', user_id=1, refresh_hash='b', expires_at=101, revoked=True)])
        db.flush()
        db.add_all([UsedRefreshToken(token_hash='oldhash', session_id='old'), UsedRefreshToken(token_hash='livehash', session_id='live')])
        db.commit()
        assert cleanup_expired_sessions(db, now=100) == 1
        assert db.get(AuthSession, 'old') is None
        assert db.get(UsedRefreshToken, 'oldhash') is None
        assert db.get(UsedRefreshToken, 'livehash') is not None
        assert db.get(AuthSession, 'live') is not None

def test_production_rejects_missing_or_sqlite_database():
    for url in ('', 'sqlite:///./unsafe.db'):
        env = dict(os.environ, NOVIN_ENV='production', DATABASE_URL=url)
        result = subprocess.run([sys.executable, '-c', 'import backend.app.core.database'], env=env, capture_output=True, text=True)
        assert result.returncode != 0
        assert 'Production requires an explicit PostgreSQL' in result.stderr

def test_production_requires_redis_configuration():
    env = dict(os.environ, NOVIN_ENV='production', DATABASE_URL='postgresql+psycopg://u:p@localhost/example', REDIS_URL='')
    result = subprocess.run([sys.executable, '-c', 'import backend.app.main'], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert 'REDIS_URL is required in production' in result.stderr
