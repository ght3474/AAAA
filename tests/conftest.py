"""Ensure test collection never connects to an externally configured database."""
import os

os.environ['NOVIN_ENV'] = 'test'
os.environ['DATABASE_URL'] = 'sqlite://'
os.environ['NOVIN_SECRET'] = 'test-secret-not-for-production-123456789'
