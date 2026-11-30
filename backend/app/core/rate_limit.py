"""Shared Redis-backed counters for authentication endpoints.

Development/test runs without REDIS_URL disable throttling; production fails
closed on a missing URL or a Redis connection error. Never trust raw forwarding
headers here: the deployment proxy must be configured separately.
"""
import hashlib
import hmac
import os
from functools import lru_cache
from fastapi import HTTPException, Request
from redis import Redis
from redis.exceptions import RedisError
from backend.app.core.security import SECRET

_SCRIPT = '''
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
local ttl = redis.call('TTL', KEYS[1])
return {count, ttl}
'''

class RedisRateLimiter:
    def __init__(self, url, prefix='novin:rate', login_ip=30, login_user=10, refresh_ip=60, window=60):
        if min(login_ip, login_user, refresh_ip, window) <= 0:
            raise ValueError('Rate limits and window must be positive')
        self.redis = Redis.from_url(url, socket_connect_timeout=2, socket_timeout=2)
        self.prefix = prefix
        self.limits = {'login_ip': login_ip, 'login_user': login_user, 'refresh_ip': refresh_ip}
        self.window = window

    def consume(self, category, identity):
        # Do not expose usernames, IPs or tokens in Redis keys.
        digest = hmac.new(SECRET.encode(), identity.encode(), hashlib.sha256).hexdigest()
        key = f'{self.prefix}:{category}:{digest}'
        try:
            count, ttl = self.redis.eval(_SCRIPT, 1, key, self.window)
        except RedisError as exc:
            raise HTTPException(status_code=503, detail='Rate limiter unavailable') from exc
        if count > self.limits[category]:
            raise HTTPException(status_code=429, detail='Too many requests', headers={'Retry-After': str(max(1, ttl))})

    def login(self, request: Request, username: str):
        self.consume('login_ip', request.client.host if request.client else 'unknown')
        self.consume('login_user', username)

    def refresh(self, request: Request):
        self.consume('refresh_ip', request.client.host if request.client else 'unknown')

class DisabledRateLimiter:
    def login(self, request, username):
        pass
    def refresh(self, request):
        pass

@lru_cache
def get_rate_limiter():
    url = os.getenv('REDIS_URL')
    if not url:
        if os.getenv('NOVIN_ENV', 'development').lower() == 'production':
            raise RuntimeError('REDIS_URL is required in production')
        return DisabledRateLimiter()
    return RedisRateLimiter(url,
        login_ip=int(os.getenv('NOVIN_LOGIN_IP_LIMIT', '30')),
        login_user=int(os.getenv('NOVIN_LOGIN_USER_LIMIT', '10')),
        refresh_ip=int(os.getenv('NOVIN_REFRESH_IP_LIMIT', '60')),
        window=int(os.getenv('NOVIN_RATE_WINDOW_SECONDS', '60')))
