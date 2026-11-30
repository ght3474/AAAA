import os
import subprocess
import sys
from pathlib import Path
import sqlalchemy as sa
from alembic import command
from alembic.config import Config

ROOT = Path(__file__).resolve().parents[1]

def alembic(db, *args):
    env = dict(os.environ, DATABASE_URL=f'sqlite:///{db}')
    return subprocess.run([sys.executable, '-m', 'alembic', *args], cwd=ROOT, env=env, capture_output=True, text=True, check=True)

def test_new_database_upgrade_and_downgrade(tmp_path):
    path = tmp_path / 'new.db'
    alembic(path, 'upgrade', 'head')
    engine = sa.create_engine(f'sqlite:///{path}')
    assert {'users', 'auth_sessions'} <= set(sa.inspect(engine).get_table_names())
    assert {c['name'] for c in sa.inspect(engine).get_columns('users')} == {'id', 'username', 'password_hash', 'role', 'active'}
    assert sa.inspect(engine).get_indexes('users')[0]['unique']
    engine.dispose()
    alembic(path, 'downgrade', 'base')
    engine = sa.create_engine(f'sqlite:///{path}')
    assert 'users' not in sa.inspect(engine).get_table_names()
    assert 'auth_sessions' not in sa.inspect(engine).get_table_names()
    engine.dispose()

def test_existing_database_stamp_preserves_data(tmp_path):
    path = tmp_path / 'old.db'
    engine = sa.create_engine(f'sqlite:///{path}')
    metadata = sa.MetaData()
    users = sa.Table('users', metadata,
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('username', sa.String(80), nullable=False, unique=True, index=True),
        sa.Column('password_hash', sa.String(256), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('active', sa.Boolean, nullable=False))
    metadata.create_all(engine)
    with engine.begin() as c:
        c.execute(users.insert().values(id=1, username='legacy', password_hash='hash', role='admin', active=True))
    alembic(path, 'stamp', '0001_initial_users')
    alembic(path, 'upgrade', 'head')
    with engine.connect() as c:
        assert c.execute(sa.select(users.c.username)).scalar_one() == 'legacy'
    engine.dispose()

def test_upgrade_from_revision_two_preserves_session(tmp_path):
    path = tmp_path / 'revision2.db'
    alembic(path, 'upgrade', '0002_auth_sessions')
    engine = sa.create_engine(f'sqlite:///{path}')
    with engine.begin() as c:
        c.execute(sa.text("INSERT INTO users (id, username, password_hash, role, active) VALUES (1, 'old', 'hash', 'admin', 1)"))
        c.execute(sa.text("INSERT INTO auth_sessions (id, user_id, refresh_hash, expires_at, revoked) VALUES ('s1', 1, 'hash', 2000000000, 0)"))
    alembic(path, 'upgrade', 'head')
    with engine.connect() as c:
        assert c.execute(sa.text('SELECT refresh_hash FROM auth_sessions WHERE id = :id'), {'id':'s1'}).scalar_one() == 'hash'
        assert c.execute(sa.text('SELECT count(*) FROM used_refresh_tokens')).scalar_one() == 0
    engine.dispose()

def test_upgrade_brands_keeps_existing_users(tmp_path):
    path = tmp_path / 'revision4.db'
    alembic(path, 'upgrade', '0004_bootstrap_guard')
    engine = sa.create_engine(f'sqlite:///{path}')
    with engine.begin() as c:
        c.execute(sa.text("INSERT INTO users (id, username, password_hash, role, active) VALUES (1, 'old', 'hash', 'admin', 1)"))
    alembic(path, 'upgrade', 'head')
    with engine.connect() as c:
        assert c.execute(sa.text('SELECT username FROM users WHERE id=1')).scalar_one() == 'old'
    assert {'brands', 'brand_changes'} <= set(sa.inspect(engine).get_table_names())
    engine.dispose()
