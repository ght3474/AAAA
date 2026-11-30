"""Delete expired session families, never live or merely revoked families.

Run periodically via an external scheduler. No scheduling service is bundled yet.
"""
import time
from sqlalchemy import delete, select
from backend.app.models import AuthSession, UsedRefreshToken

def cleanup_expired_sessions(db, now=None):
    cutoff = int(time.time()) if now is None else int(now)
    expired = select(AuthSession.id).where(AuthSession.expires_at <= cutoff)
    db.execute(delete(UsedRefreshToken).where(UsedRefreshToken.session_id.in_(expired)))
    result = db.execute(delete(AuthSession).where(AuthSession.expires_at <= cutoff))
    db.commit()
    return result.rowcount

def main():
    from backend.app.core.database import SessionLocal
    with SessionLocal() as db:
        count = cleanup_expired_sessions(db)
    print(f'Expired sessions removed: {count}')

if __name__ == '__main__':
    main()
