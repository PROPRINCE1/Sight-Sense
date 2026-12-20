import json
from dataclasses import replace
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from threading import Thread

import duckdb
import pandas as pd
import pytest

from src.analytics.patterns import detect
from src.analytics.utility import breakdown
from src.database.queries import Filters, explore
from src.database.schema import publish
from src.demo import demo_database, demo_series
from src.intelligence.evidence import report
from src.server import api
from src.server import handler
from src.visualization.maps import cells


def test_browser_requests_and_missing_paths(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr('src.server.DIST', tmp_path)
    (tmp_path / 'favicon.svg').write_bytes(b'<svg/>')
    with ThreadingHTTPServer(('127.0.0.1', 0), handler(tmp_path / 'test.duckdb')) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            def request(path, method='GET'):
                client = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                try:
                    client.request(method, path)
                    response = client.getresponse()
                    return response.status, response.read()
                finally:
                    client.close()

            assert request('/favicon.ico') == (200, b'<svg/>')
            assert request('/.well-known/appspecific/com.chrome.devtools.json')[0] == 404
            assert not capsys.readouterr().err
            assert request('/assets/missing.js?team_id=private')[0] == 404
            assert request('/api/missing?series=private', 'POST')[0] == 404
            errors = capsys.readouterr().err
            assert 'GET /assets/missing.js' in errors and 'POST /api/missing' in errors
            assert 'private' not in errors
        finally:
            server.shutdown()
            thread.join()


def test_report_is_scoped_escaped_and_resolvable():
    with demo_database() as db:
        scout = explore(db, Filters('north', 'Ascent', 'defender'))
        own = explore(db, Filters('c9', 'Ascent', 'defender'))
        selected = explore(db, Filters('north', 'Ascent', 'defender', player_id='north-3'))
    assert selected.profile.iloc[0].holder_share == 0.75
    assert breakdown(scout.casts).iloc[0].ability == 'alarmbot'
    finding = detect(scout.rounds, scout.casts)[0]
    assert (finding.earlier.hits, finding.later.hits) == (15, 11)
    page = report(scout, finding, True, False)
    assert 'Synthetic practice data' in page and '<svg' in page and '26/40' in page
    assert 'Hypothesis:' in page and 'VOD check:' in page and 'Orbit' not in page
    assert all(ref in page for ref in finding.events.event_id)
    assert all(ref in page for ref in scout.weapons.event_id)
    with pytest.raises(ValueError, match='Unresolved'):
        report(own, finding, True, True)
    own_page = report(own, detect(own.rounds, own.casts)[0], True, True)
    assert 'Orbit' in own_page and 'Iris' not in own_page and 'Northstar' not in own_page
    scout.rounds['team_name'] = '<script>alert(1)</script>'
    escaped = report(scout, replace(finding, player_name='<script>'), False, False)
    assert '<script>' not in escaped and '&lt;script&gt;' in escaped
    assert 'Hypothesis:' not in report(scout, None, True, False)


def test_cells_preserve_negative_coordinates_and_empty_space():
    events = pd.DataFrame({'x': [-1, -500, 1000, None], 'y': [1, 2, 0, None]})
    assert cells(events, 500).to_dict('records') == [dict(x=-500, y=0, count=2), dict(x=1000, y=0, count=1)]


def test_local_api_switch_and_empty_round(tmp_path):
    path = tmp_path / 'test.duckdb'
    assert json.loads(api(path, '/api/catalog', {}))['options'] == []
    with duckdb.connect(path) as db:
        publish(db, demo_series(0))
    catalog = json.loads(api(path, '/api/catalog', {}))
    assert catalog['synthetic'] and catalog['abilities']['alarmbot'] == 'Placeable'
    assert {row['team_id'] for row in catalog['options'] if row['own']} == {'c9'}
    choices = [row for row in catalog['options'] if row['player_id'] == 'north-1'
               and row['map'] == 'Ascent' and row['side'] == 'defender']
    assert {n for row in choices for n in row['round_numbers']} == set(range(1, 11))
    assert all(row['round_numbers'] == sorted(set(row['round_numbers'])) for row in choices)
    params = dict(team_id='north', competition='Practice league', map='Ascent', side='defender')
    scout = json.loads(api(path, '/api/scout', params))
    selection = dict(**params, snapshot=scout['snapshot'], finding=scout['findings'][0]['id'])
    page = api(path, '/api/report', selection).decode()
    assert 'Iris' in page and 'Orbit' not in page
    own = json.loads(api(path, '/api/scout', dict(params, team_id='c9')))
    assert {row['player_name'] for row in own['casts']}.isdisjoint({'Iris', 'Flint', 'Ash'})
    with pytest.raises(ValueError, match='Finding'):
        api(path, '/api/report', dict(selection, team_id='c9'))
    with pytest.raises(ValueError, match='snapshot'):
        api(path, '/api/report', dict(selection, snapshot='stale'))
    empty = json.loads(api(path, '/api/scout', dict(params, round_no='99')))
    assert empty['casts'] == empty['weapons'] == empty['findings'] == empty['audit'] == []
    with pytest.raises(ValueError, match='thresholds'):
        api(path, '/api/scout', dict(params, size='0'))


def test_offline_map_and_weapon_first_brief():
    with demo_database(1) as db:
        scout = explore(db, Filters('north', 'Ascent', 'defender'))
    scout.rounds['version'] = scout.casts['version'] = '13.05'
    # Shift the synthetic sample into the supported coordinate frame.
    scout.casts['y'] -= 4500
    f = detect(scout.rounds, scout.casts)[0]
    page = report(scout, f, True, False, weapons_first=True)
    assert 'data:image/png;base64,' in page and 'rotate(90 256 256)' in page
    assert page.index('Operator · Holder share') < page.index('Matching casts')
    assert '<progress' in page and '<table' not in page
    assert 'Times and sources' in page and 'Test Fixture' not in page
    assert all(ref in page for ref in f.events.event_id)
    scout.casts['version'] = scout.rounds['version'] = 'unsupported'
    grid = report(scout, detect(scout.rounds, scout.casts)[0], True, False)
    assert 'Coordinate grid' in grid and 'data:image/png' not in grid


def test_catalog_refreshes_after_another_series_is_published(tmp_path):
    path = tmp_path / 'library.duckdb'
    with duckdb.connect(path) as db:
        publish(db, demo_series(0))
    first = api(path, '/api/catalog', {})
    assert first == api(path, '/api/catalog', {})
    with duckdb.connect(path) as db:
        publish(db, demo_series(1))
    options = json.loads(api(path, '/api/catalog', {}))['options']
    assert {o['series_id'] for o in options} == {'demo-01', 'demo-02'}
