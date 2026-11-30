"""Validation of server URLs; loopback HTTP is permitted for local development only."""
from urllib.parse import urlsplit

def is_allowed_server_url(value: str) -> bool:
    try:
        parsed = urlsplit(value)
        # Reject credentials, paths and query/fragment to avoid ambiguous base URLs.
        if parsed.username is not None or parsed.password is not None or parsed.path not in ('', '/') or parsed.query or parsed.fragment:
            return False
        if parsed.hostname is None or parsed.port == 0:
            return False
        if parsed.scheme == 'https':
            return True
        return parsed.scheme == 'http' and parsed.hostname in ('127.0.0.1', 'localhost', '::1')
    except ValueError:
        return False
