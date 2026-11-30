"""Small synchronous API client, intended to be called only from a worker thread.

Credentials are kept in memory only. No mutation is automatically retried.
"""
import httpx
try:
    from .server_url import is_allowed_server_url
except ImportError:
    from server_url import is_allowed_server_url

class ApiClient:
    def __init__(self, base_url, transport=None):
        if not is_allowed_server_url(base_url):
            raise ValueError('Invalid server URL')
        self.base_url = base_url.rstrip('/')
        self.transport = transport
        self.access_token = None
        self.refresh_token = None
        self.role = None

    def _request(self, method, path, *, authorized=True, **kwargs):
        headers = {'Authorization': f'Bearer {self.access_token}'} if authorized and self.access_token else {}
        with httpx.Client(base_url=self.base_url, timeout=10, transport=self.transport) as client:
            response = client.request(method, '/api/v1' + path, headers=headers, **kwargs)
            response.raise_for_status()
            return response.json() if response.status_code != 204 else None

    def login(self, username, password):
        tokens = self._request('POST', '/auth/login', authorized=False, json={'username': username, 'password': password})
        self.access_token, self.refresh_token = tokens['access_token'], tokens['refresh_token']
        try:
            profile = self._request('GET', '/auth/me')
        except Exception:
            # Revoke the newly-created session where possible before dropping credentials.
            try:
                self.logout()
            except httpx.HTTPError:
                self.clear()
            raise
        self.role = profile['role']
        return profile

    def refresh(self):
        if not self.refresh_token:
            raise ValueError('No active session')
        # Never retry a refresh request: a lost response followed by a retry triggers replay revocation.
        try:
            tokens = self._request('POST', '/auth/refresh', authorized=False, json={'refresh_token': self.refresh_token})
        except (httpx.HTTPError, ValueError):
            self.clear()
            raise
        self.access_token, self.refresh_token = tokens['access_token'], tokens['refresh_token']

    def logout(self):
        token = self.refresh_token
        try:
            if token:
                self._request('POST', '/auth/logout', authorized=False, json={'refresh_token': token})
        finally:
            self.clear()

    def clear(self):
        self.access_token = self.refresh_token = self.role = None

    def brands(self, query='', limit=50, offset=0):
        return self._request('GET', '/brands', params={'q': query, 'limit': limit, 'offset': offset})

    def create_brand(self, name, description=''):
        return self._request('POST', '/brands', json={'name': name, 'description': description})
