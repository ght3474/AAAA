"""API tests use a fresh temporary database per test, including parallel refresh."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.main import app, Base, User, passwords
from backend.app.core.database import db as database_dependency

@pytest.fixture
def session_factory(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path / "test.db"}', connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)  # Isolated test schema only; production uses Alembic.
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        db.add(User(username='admin', password_hash=passwords.hash('admin-password-123'), role='admin'))
        db.commit()
    yield factory
    engine.dispose()

@pytest.fixture
def client(session_factory):
    def test_db():
        with session_factory() as db:
            yield db
    app.dependency_overrides[database_dependency] = test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

def token(client, username, password):
    response = client.post('/auth/login', json={'username': username, 'password': password})
    assert response.status_code == 200
    return {'Authorization': 'Bearer ' + response.json()['access_token']}

def test_auth_and_roles(client):
    assert client.get('/auth/me').status_code == 401
    assert client.post('/auth/login', json={'username':'admin', 'password':'wrong'}).status_code == 401
    headers = token(client, 'admin', 'admin-password-123')
    assert client.get('/auth/me', headers=headers).json()['role'] == 'admin'
    body = {'username':'analyst', 'password':'analyst-password-123', 'role':'analyst'}
    assert client.post('/users', headers=headers, json=body).status_code == 201
    assert client.post('/users', headers=headers, json=body).status_code == 409
    analyst = token(client, 'analyst', 'analyst-password-123')
    assert client.get('/users', headers=analyst).status_code == 403
    assert len(client.get('/users', headers=headers).json()) == 2
    assert client.get('/auth/me', headers={'Authorization':'Bearer invalid'}).status_code == 401

def test_versioned_routes_and_inactive_user(client, session_factory):
    headers = token(client, 'admin', 'admin-password-123')
    assert client.get('/api/v1/auth/me', headers=headers).status_code == 200
    assert client.post('/api/v1/auth/login', json={'username': 'absent', 'password': 'wrong'}).status_code == 401
    with session_factory() as db:
        user = db.query(User).filter_by(username='admin').one()
        user.active = False
        db.commit()
    try:
        assert client.get('/api/v1/auth/me', headers=headers).status_code == 401
        assert client.post('/api/v1/auth/login', json={'username': 'admin', 'password': 'admin-password-123'}).status_code == 401
    finally:
        with session_factory() as db:
            user = db.query(User).filter_by(username='admin').one()
            user.active = True
            db.commit()

def test_refresh_rotation_logout_and_session_isolation(client):
    first = client.post('/api/v1/auth/login', json={'username':'admin','password':'admin-password-123'}).json()
    second = client.post('/api/v1/auth/login', json={'username':'admin','password':'admin-password-123'}).json()
    old_access = {'Authorization': 'Bearer ' + first['access_token']}
    response = client.post('/api/v1/auth/refresh', json={'refresh_token': first['refresh_token']})
    assert response.status_code == 200
    rotated = response.json()
    assert client.get('/api/v1/auth/me', headers=old_access).status_code == 200
    assert client.post('/api/v1/auth/refresh', json={'refresh_token': first['refresh_token']}).status_code == 401
    # Replay revokes the affected session, including already-issued access tokens.
    assert client.get('/api/v1/auth/me', headers=old_access).status_code == 401
    assert client.post('/api/v1/auth/refresh', json={'refresh_token': rotated['refresh_token']}).status_code == 401
    assert client.get('/api/v1/auth/me', headers={'Authorization':'Bearer ' + second['access_token']}).status_code == 200


def test_logout_invalidates_session(client):
    tokens = client.post('/api/v1/auth/login', json={'username':'admin','password':'admin-password-123'}).json()
    headers = {'Authorization': 'Bearer ' + tokens['access_token']}
    assert client.post('/api/v1/auth/logout', json={'refresh_token': tokens['refresh_token']}).status_code == 204
    assert client.get('/api/v1/auth/me', headers=headers).status_code == 401
    assert client.post('/api/v1/auth/refresh', json={'refresh_token': tokens['refresh_token']}).status_code == 401

def test_replay_of_older_generation_and_unknown_token(client):
    tokens = client.post('/api/v1/auth/login', json={'username':'admin','password':'admin-password-123'}).json()
    first = tokens['refresh_token']
    next_tokens = client.post('/api/v1/auth/refresh', json={'refresh_token': first}).json()
    last_tokens = client.post('/api/v1/auth/refresh', json={'refresh_token': next_tokens['refresh_token']}).json()
    assert client.post('/api/v1/auth/refresh', json={'refresh_token': 'x'*64}).status_code == 401
    assert client.get('/api/v1/auth/me', headers={'Authorization':'Bearer '+last_tokens['access_token']}).status_code == 200
    assert client.post('/api/v1/auth/refresh', json={'refresh_token': first}).status_code == 401
    assert client.get('/api/v1/auth/me', headers={'Authorization':'Bearer '+last_tokens['access_token']}).status_code == 401

def test_user_session_management_is_scoped(client):
    a = client.post('/api/v1/auth/login', json={'username':'admin','password':'admin-password-123'}).json()
    assert client.post('/api/v1/users', headers={'Authorization':'Bearer '+a['access_token']}, json={'username':'analyst','password':'analyst-password-123','role':'analyst'}).status_code == 201
    b = client.post('/api/v1/auth/login', json={'username':'analyst','password':'analyst-password-123'}).json()
    ah = {'Authorization':'Bearer '+a['access_token']}
    bh = {'Authorization':'Bearer '+b['access_token']}
    analyst_sessions = client.get('/api/v1/auth/sessions', headers=bh).json()
    import jwt
    from backend.app.core.security import SECRET
    target = jwt.decode(b['access_token'], SECRET, algorithms=['HS256'])['sid']
    assert target in [s['id'] for s in analyst_sessions]
    assert client.delete('/api/v1/auth/sessions/'+target, headers=ah).status_code == 404
    assert client.get('/api/v1/auth/me', headers=bh).status_code == 200
    assert client.delete('/api/v1/auth/sessions/'+target, headers=bh).status_code == 204
    assert client.get('/api/v1/auth/me', headers=bh).status_code == 401
    assert client.post('/api/v1/auth/refresh', json={'refresh_token':b['refresh_token']}).status_code == 401

def test_concurrent_refresh_replay_revokes_family(client):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    tokens = client.post('/api/v1/auth/login', json={'username':'admin','password':'admin-password-123'}).json()
    barrier = Barrier(2)
    def refresh():
        barrier.wait(timeout=5)
        return client.post('/api/v1/auth/refresh', json={'refresh_token': tokens['refresh_token']})
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: refresh(), range(2)))
    assert sorted(r.status_code for r in outcomes) == [200, 401]
    winner = next(r.json() for r in outcomes if r.status_code == 200)
    assert client.get('/api/v1/auth/me', headers={'Authorization':'Bearer ' + winner['access_token']}).status_code == 401

def test_brand_registry_permissions_history_pagination_and_conflict(client):
    admin = token(client, 'admin', 'admin-password-123')
    assert client.get('/api/v1/brands').status_code == 401
    assert client.post('/api/v1/users', headers=admin, json={'username':'expert','password':'expert-password-123','role':'analyst'}).status_code == 201
    analyst = token(client, 'expert', 'expert-password-123')
    assert client.post('/api/v1/brands', headers=analyst, json={'name':'نام'}).status_code == 403
    assert client.post('/api/v1/brands', headers=admin, json={'name':'  '}).status_code == 422
    first = client.post('/api/v1/brands', headers=admin, json={'name':' برند الف ', 'description':'اطلاعات دستی'})
    assert first.status_code == 201
    brand = first.json()
    assert brand['name'] == 'برند الف' and brand['version'] == 1
    assert client.post('/api/v1/brands', headers=admin, json={'name':'برند الف'}).status_code == 409
    assert client.post('/api/v1/brands', headers=admin, json={'name':'برند ب'}).status_code == 201
    page = client.get('/api/v1/brands', headers=analyst, params={'q':'برند', 'limit':1, 'offset':1}).json()
    assert page['total'] == 2 and len(page['items']) == 1
    assert client.get('/api/v1/brands', headers=analyst, params={'q':'%'}).json()['total'] == 0
    assert client.put(f"/api/v1/brands/{brand['id']}", headers=analyst, json={'name':'تغییر', 'version':1}).status_code == 403
    changed = client.put(f"/api/v1/brands/{brand['id']}", headers=admin, json={'name':'برند جدید', 'description':'اصلاح', 'version':1})
    assert changed.status_code == 200 and changed.json()['version'] == 2
    assert client.put(f"/api/v1/brands/{brand['id']}", headers=admin, json={'name':'بازنویسی قدیمی', 'version':1}).status_code == 409
    history = client.get(f"/api/v1/brands/{brand['id']}/history", headers=analyst).json()
    assert len(history) == 2 and history[0]['before']['name'] == 'برند الف'
    assert history[0]['after']['name'] == 'برند جدید'
    assert client.get('/api/v1/brands/99999', headers=analyst).status_code == 404

def test_desktop_api_client_against_backend(client):
    """Exercise the desktop client's protocol against the real FastAPI app in-process."""
    import httpx
    from desktop.api_client import ApiClient
    def handler(request):
        result = client.request(request.method, request.url.raw_path.decode(), content=request.content, headers=dict(request.headers))
        return httpx.Response(result.status_code, headers=dict(result.headers), content=result.content, request=request)
    api = ApiClient('https://novin.test', transport=httpx.MockTransport(handler))
    assert api.login('admin', 'admin-password-123')['role'] == 'admin'
    assert api.create_brand('برند تست')['name'] == 'برند تست'
    assert api.brands(query='برند')['total'] == 1
    api.refresh()
    assert api.brands()['total'] == 1
    api.logout()
    assert api.access_token is None

def test_rate_limit_shared_redis_and_fail_closed(client):
    import os
    import uuid
    import pytest
    from concurrent.futures import ThreadPoolExecutor
    from fastapi import HTTPException
    from backend.app.main import app
    from backend.app.core.rate_limit import RedisRateLimiter, get_rate_limiter
    url = os.getenv('NOVIN_TEST_REDIS_URL')
    if not url:
        pytest.skip('Set NOVIN_TEST_REDIS_URL to an isolated Redis for integration test')
    prefix = 'novin:test:' + uuid.uuid4().hex
    first = RedisRateLimiter(url, prefix=prefix, login_user=2)
    second = RedisRateLimiter(url, prefix=prefix, login_user=2)
    try:
        # Separate limiter instances share state through the same Redis server.
        def consume(limiter):
            try:
                limiter.consume('login_user', 'same-user')
                return 200
            except HTTPException as exc:
                return exc.status_code
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(consume, [first, second] * 4))
        assert outcomes.count(200) == 2 and outcomes.count(429) == 6
        app.dependency_overrides[get_rate_limiter] = lambda: RedisRateLimiter(url, prefix=prefix, login_user=1)
        assert client.get('/api/v1/ready').json() == {'database':'ok', 'redis_rate_limiter':'ok'}
        assert client.post('/api/v1/auth/login', json={'username':'admin', 'password':'wrong'}).status_code == 401
        limited = client.post('/auth/login', json={'username':'admin', 'password':'wrong'})
        assert limited.status_code == 429 and int(limited.headers['retry-after']) > 0
        assert all(b'admin' not in key for key in first.redis.scan_iter(prefix + '*'))
    finally:
        app.dependency_overrides.pop(get_rate_limiter, None)
        keys = list(first.redis.scan_iter(prefix + '*'))
        if keys:
            first.redis.delete(*keys)
        first.redis.close()
        second.redis.close()
    broken = RedisRateLimiter('redis://127.0.0.1:1/0')
    with pytest.raises(HTTPException) as exc:
        broken.consume('refresh_ip', 'test')
    assert exc.value.status_code == 503

def test_readiness_checks_actual_dependencies(client):
    from backend.app.core.rate_limit import RedisRateLimiter, get_rate_limiter
    from backend.app.main import app
    assert client.get('/api/v1/ready').json() == {'database':'ok', 'redis_rate_limiter':'disabled'}
    app.dependency_overrides[get_rate_limiter] = lambda: RedisRateLimiter('redis://127.0.0.1:1/0')
    try:
        response = client.get('/api/v1/ready')
        assert response.status_code == 503 and response.json()['detail'] == 'Dependency unavailable'
    finally:
        app.dependency_overrides.pop(get_rate_limiter, None)

def test_rate_limit_across_processes():
    import os
    import subprocess
    import sys
    import uuid
    import pytest
    from redis import Redis
    url = os.getenv('NOVIN_TEST_REDIS_URL')
    if not url:
        pytest.skip('Set NOVIN_TEST_REDIS_URL to an isolated Redis for integration test')
    prefix = 'novin:test:' + uuid.uuid4().hex
    code = '''
import os
from fastapi import HTTPException
from backend.app.core.rate_limit import RedisRateLimiter
r = RedisRateLimiter(os.environ['NOVIN_TEST_REDIS_URL'], prefix=os.environ['TEST_PREFIX'], login_user=2)
try:
    r.consume('login_user', 'multi-process')
    print('allowed')
except HTTPException as exc:
    print(exc.status_code)
'''
    env = dict(os.environ, TEST_PREFIX=prefix)
    processes = [subprocess.Popen([sys.executable, '-c', code], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(5)]
    redis = Redis.from_url(url)
    try:
        results = []
        for proc in processes:
            out, err = proc.communicate(timeout=30)
            assert proc.returncode == 0, err
            results.append(out.strip())
        assert results.count('allowed') == 2 and results.count('429') == 3
    finally:
        keys = list(redis.scan_iter(prefix + '*'))
        if keys:
            redis.delete(*keys)
        redis.close()
