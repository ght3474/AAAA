"""Initialize the development database and create the first administrator."""
import getpass
from sqlalchemy import select
from backend.app.main import Base, User, engine, passwords, SessionLocal

def main():
    Base.metadata.create_all(engine)
    username = input('Administrator username: ').strip()
    password = getpass.getpass('Administrator password (at least 12 characters): ')
    if not username or len(username) > 80 or len(password) < 12 or len(password) > 128:
        raise SystemExit('Invalid username or password length')
    if password != getpass.getpass('Repeat password: '):
        raise SystemExit('Passwords do not match')
    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.role == 'admin')):
            raise SystemExit('An administrator already exists')
        db.add(User(username=username, password_hash=passwords.hash(password), role='admin'))
        db.commit()
    print('Administrator created')

if __name__ == '__main__':
    main()
