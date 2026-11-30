import httpx
import pytest
from desktop.api_client import ApiClient

def test_client_login_refresh_logout_and_brand_requests():
    seen = []
    def handler(request):
        seen.append((request.method, request.url.path, request.headers.get('authorization')))
        if request.url.path == '/api/v1/auth/login':
            return httpx.Response(200, json={'access_token':'a1','refresh_token':'r1'})
        if request.url.path == '/api/v1/auth/me':
            return httpx.Response(200, json={'username':'admin','role':'admin'})
        if request.url.path == '/api/v1/auth/refresh':
            return httpx.Response(200, json={'access_token':'a2','refresh_token':'r2'})
        if request.url.path == '/api/v1/brands':
            return httpx.Response(200, json={'items':[], 'total':0})
        return httpx.Response(204)
    api = ApiClient('https://example.test', transport=httpx.MockTransport(handler))
    assert api.login('admin','password')['role'] == 'admin'
    assert api.brands()['total'] == 0
    api.refresh()
    api.brands()
    api.logout()
    assert ('GET', '/api/v1/brands', 'Bearer a1') in seen
    assert ('GET', '/api/v1/brands', 'Bearer a2') in seen
    assert api.access_token is None and api.refresh_token is None

def test_refresh_network_failure_is_not_retried_and_forgets_credentials():
    calls = []
    def handler(request):
        calls.append(request.url.path)
        raise httpx.ConnectError('unavailable', request=request)
    api = ApiClient('https://example.test', transport=httpx.MockTransport(handler))
    api.access_token, api.refresh_token = 'a', 'r'
    with pytest.raises(httpx.ConnectError):
        api.refresh()
    assert calls == ['/api/v1/auth/refresh']
    assert api.access_token is None and api.refresh_token is None

def test_client_forwards_pagination():
    def handler(request):
        assert request.url.params['q'] == 'برند'
        assert request.url.params['offset'] == '50'
        assert request.url.params['limit'] == '25'
        return httpx.Response(200, json={'items': [], 'total': 0})
    api = ApiClient('https://example.test', transport=httpx.MockTransport(handler))
    api.access_token = 'a'
    assert api.brands('برند', limit=25, offset=50)['items'] == []
