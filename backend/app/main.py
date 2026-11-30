"""API entrypoint. Legacy imports are retained for compatibility."""
from fastapi import FastAPI
from backend.app.core.database import Base, DATABASE_URL, SessionLocal, db, engine
from backend.app.core.security import SECRET, admin, bearer, current_user, passwords
from backend.app.models import User
from backend.app.api.routes import Credentials, CreateUser, router
from backend.app.api.brands import router as brands_router
from backend.app.core.database import ENVIRONMENT
from backend.app.core.rate_limit import get_rate_limiter

# Validate required rate-limit configuration before serving production traffic.
if ENVIRONMENT == 'production':
    get_rate_limiter()

app = FastAPI(title='NOVIN INTELLIGENCE API', version='0.2.0')
app.include_router(router, prefix='/api/v1')
# Existing desktop clients continue to work while they migrate to versioned routes.
app.include_router(router, include_in_schema=False)

app.include_router(brands_router, prefix='/api/v1')
