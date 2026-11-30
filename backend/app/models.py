from sqlalchemy import BigInteger, Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.core.database import Base

class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(20), default='analyst')
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class AuthSession(Base):
    __tablename__ = 'auth_sessions'
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    refresh_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[int] = mapped_column(BigInteger())
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)

class UsedRefreshToken(Base):
    __tablename__ = 'used_refresh_tokens'
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey('auth_sessions.id', ondelete='CASCADE'), index=True)

class BootstrapGuard(Base):
    """Singleton inserted in the same transaction as the first administrator."""
    __tablename__ = 'bootstrap_guard'
    id: Mapped[int] = mapped_column(primary_key=True)

class Brand(Base):
    """A manually maintained brand; no automatically verified claims."""
    __tablename__ = 'brands'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    description: Mapped[str] = mapped_column(String(2000), default='')
    created_at: Mapped[int] = mapped_column(BigInteger())
    updated_at: Mapped[int] = mapped_column(BigInteger())
    created_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    updated_by: Mapped[int] = mapped_column(ForeignKey('users.id'))
    version: Mapped[int] = mapped_column(default=1)

class BrandChange(Base):
    __tablename__ = 'brand_changes'
    id: Mapped[int] = mapped_column(primary_key=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey('brands.id'), index=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    operation: Mapped[str] = mapped_column(String(20))
    before_json: Mapped[str] = mapped_column(String(5000))
    after_json: Mapped[str] = mapped_column(String(5000))
    occurred_at: Mapped[int] = mapped_column(BigInteger())
