"""Create the first administrator after applying Alembic migrations."""
import getpass
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from backend.app.main import User, passwords, SessionLocal
from backend.app.models import BootstrapGuard

def create_first_admin(factory, username, password):
    if not username or len(username) > 80 or len(password) < 12 or len(password) > 128:
        raise ValueError('Invalid username or password length')
    # Compute before taking the lock; no credentials are logged.
    password_hash = passwords.hash(password)
    with factory() as db:
        try:
            # The unique singleton serializes concurrent bootstrap transactions.
            db.add(BootstrapGuard(id=1))
            db.flush()
            if db.scalar(select(User.id).where(User.role == 'admin')):
                db.rollback()
                raise ValueError('An administrator already exists')
            db.add(User(username=username, password_hash=password_hash, role='admin'))
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise ValueError('Bootstrap already completed or username exists') from exc

def main():
    username = input('Administrator username: ').strip()
    password = getpass.getpass('Administrator password (at least 12 characters): ')
    if password != getpass.getpass('Repeat password: '):
        raise SystemExit('Passwords do not match')
    try:
        create_first_admin(SessionLocal, username, password)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    print('Administrator created')

if __name__ == '__main__':
    main()
