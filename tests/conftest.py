"""Ensure test collection never connects to an externally configured database."""
import os

os.environ['NOVIN_ENV'] = 'test'
os.environ['DATABASE_URL'] = 'sqlite://'
os.environ['NOVIN_SECRET'] = 'test-secret-not-for-production-123456789'

# Tests opt in to a disposable Redis explicitly via NOVIN_TEST_REDIS_URL.
os.environ.pop('REDIS_URL', None)
