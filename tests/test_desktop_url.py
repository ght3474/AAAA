from desktop.server_url import is_allowed_server_url

def test_server_url():
    assert is_allowed_server_url('http://localhost:8000')
    assert is_allowed_server_url('http://127.0.0.1:8000')
    assert is_allowed_server_url('https://server.example:443')
    for url in ['http://localhost:8000@evil.example', 'http://127.0.0.1.evil.example:8000', 'http://server.example', 'https://user:pass@server.example', 'https://server.example/api', 'https://server.example:bad', 'https://server.example?x=1']:
        assert not is_allowed_server_url(url), url
