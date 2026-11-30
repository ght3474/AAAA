import os
import tempfile

fd, path = tempfile.mkstemp(suffix='.db')
os.close(fd)
os.environ['DATABASE_URL'] = 'sqlite:///' + path
os.environ['NOVIN_SECRET'] = 'test-secret-not-for-production-123456789'
from fastapi.testclient import TestClient
from backend.app.main import app, Base, engine, SessionLocal, User, passwords

Base.metadata.create_all(engine)
with SessionLocal() as db:
    db.add(User(username='admin', password_hash=passwords.hash('admin-password-123'), role='admin'))
    db.commit()
client = TestClient(app)

def token(username, password):
    response = client.post('/auth/login', json={'username': username, 'password': password})
    assert response.status_code == 200
    return {'Authorization': 'Bearer ' + response.json()['access_token']}

def test_auth_and_roles():
    assert client.get('/auth/me').status_code == 401
    assert client.post('/auth/login', json={'username':'admin', 'password':'wrong'}).status_code == 401
    headers = token('admin', 'admin-password-123')
    assert client.get('/auth/me', headers=headers).json()['role'] == 'admin'
    body = {'username':'analyst', 'password':'analyst-password-123', 'role':'analyst'}
    assert client.post('/users', headers=headers, json=body).status_code == 201
    assert client.post('/users', headers=headers, json=body).status_code == 409
    analyst = token('analyst', 'analyst-password-123')
    assert client.get('/users', headers=analyst).status_code == 403
    assert len(client.get('/users', headers=headers).json()) == 2
    assert client.get('/auth/me', headers={'Authorization':'Bearer invalid'}).status_code == 401

def test_versioned_routes_and_inactive_user():
    headers = token('admin', 'admin-password-123')
    assert client.get('/api/v1/auth/me', headers=headers).status_code == 200
    assert client.post('/api/v1/auth/login', json={'username': 'absent', 'password': 'wrong'}).status_code == 401
    with SessionLocal() as db:
        user = db.query(User).filter_by(username='admin').one()
        user.active = False
        db.commit()
    try:
        assert client.get('/api/v1/auth/me', headers=headers).status_code == 401
        assert client.post('/api/v1/auth/login', json={'username': 'admin', 'password': 'admin-password-123'}).status_code == 401
    finally:
        with SessionLocal() as db:
            user = db.query(User).filter_by(username='admin').one()
            user.active = True
            db.commit()

def test_refresh_rotation_logout_and_session_isolation():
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


def test_logout_invalidates_session():
    tokens = client.post('/api/v1/auth/login', json={'username':'admin','password':'admin-password-123'}).json()
    headers = {'Authorization': 'Bearer ' + tokens['access_token']}
    assert client.post('/api/v1/auth/logout', json={'refresh_token': tokens['refresh_token']}).status_code == 204
    assert client.get('/api/v1/auth/me', headers=headers).status_code == 401
    assert client.post('/api/v1/auth/refresh', json={'refresh_token': tokens['refresh_token']}).status_code == 401

def test_replay_of_older_generation_and_unknown_token():
    tokens = client.post('/api/v1/auth/login', json={'username':'admin','password':'admin-password-123'}).json()
    first = tokens['refresh_token']
    next_tokens = client.post('/api/v1/auth/refresh', json={'refresh_token': first}).json()
    last_tokens = client.post('/api/v1/auth/refresh', json={'refresh_token': next_tokens['refresh_token']}).json()
    assert client.post('/api/v1/auth/refresh', json={'refresh_token': 'x'*64}).status_code == 401
    assert client.get('/api/v1/auth/me', headers={'Authorization':'Bearer '+last_tokens['access_token']}).status_code == 200
    assert client.post('/api/v1/auth/refresh', json={'refresh_token': first}).status_code == 401
    assert client.get('/api/v1/auth/me', headers={'Authorization':'Bearer '+last_tokens['access_token']}).status_code == 401

def test_user_session_management_is_scoped():
    a = client.post('/api/v1/auth/login', json={'username':'admin','password':'admin-password-123'}).json()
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

def test_concurrent_refresh_replay_revokes_family():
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
