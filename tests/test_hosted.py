"""Exercise the production host and proxy headers on loopback only."""

import base64
import json
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit

import pytest

from src.ingestion.sample import PROJECT, data_dir
from src.server import handler


@pytest.fixture
def hosted(tmp_path, monkeypatch):
    rule, = json.loads((PROJECT / 'web/vercel.json').read_text())['rewrites']
    assert rule['source'] == '/api/:path*'
    origin = urlsplit(rule['destination'])
    assert origin.scheme == 'https' and origin.path == '/api/:path*'
    monkeypatch.setenv('RAILWAY_PUBLIC_DOMAIN', origin.hostname)
    monkeypatch.delenv('STL_DATA_DIR', raising=False)
    monkeypatch.setenv('RAILWAY_VOLUME_MOUNT_PATH', str(tmp_path))
    assert data_dir() == tmp_path
    monkeypatch.setattr('src.server.DIST', PROJECT / 'web/public')
    database = tmp_path / 'sight-sense.duckdb'

    def start(password):
        monkeypatch.setenv('SIGHT_SENSE_PASSWORD', password)
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler(database))
        servers.append(server)
        Thread(target=server.serve_forever, daemon=True).start()

        def request(path, body=None, **headers):
            client = HTTPConnection('127.0.0.1', server.server_port, timeout=10)
            try:
                client.request('GET' if body is None else 'POST', path, body,
                               {'Host': origin.hostname, **headers})
                response = client.getresponse()
                return response.status, response.read()
            finally:
                client.close()

        return request

    servers = []
    try:
        yield start
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


def test_hosted_proxy_round_trip(hosted):
    request = hosted('test-only')
    auth = {'Authorization': 'Basic ' + base64.b64encode(b'scout:test-only').decode()}
    assert request('/api/health', Host='healthcheck.railway.app') == (200, b'{"ok":true}')
    assert request('/favicon.ico')[0] == 200
    assert request('/favicon.ico', Host='bad.invalid')[0] == 403
    assert request('/api/catalog')[0] == 401
    assert request('/api/scout')[0] == 401
    assert request('/api/report')[0] == 401
    assert request('/api/catalog', Authorization='Basic invalid')[0] == 401
    csv = (PROJECT / 'web/public/rounds.csv').read_bytes().strip() + (
        b'\npractice,1,1,Ascent,13.05,Blue,defender,Alex,Jett,2026-01-01T10:00:01Z,cast,cloudburst,30,-40,,')
    upload = {'Origin': 'https://example.vercel.app', 'Content-Type': 'application/octet-stream'}
    assert request('/api/import', b'', **auth, **upload)[0] == 403
    upload['X-Sight-Sense-Upload'] = '1'
    assert request('/api/import', b'', **upload)[0] == 401
    assert request('/api/import', b'', **auth, **upload, **{'Sec-Fetch-Site':'cross-site'})[0] == 403
    assert request('/api/import', csv, **auth, **upload)[0] == 201
    status, content = request('/api/catalog', **auth)
    assert status == 200 and json.loads(content)['options'][0]['map'] == 'ascent'
    query = '?competition=Local+rounds&team_id=local%3ABlue&map=ascent&side=defender'
    status, content = request('/api/scout' + query, **auth)
    scout = json.loads(content)
    assert status == 200 and len(scout['casts']) == 1
    assert request('/api/report' + query + '&snapshot=' + scout['snapshot'], **auth)[0] == 200
    assert hosted('')('/api/catalog')[0] == 503


def test_hosted_empty_library(hosted):
    request = hosted('')
    status, content = request('/api/catalog')
    assert status == 200 and not json.loads(content)['options']
