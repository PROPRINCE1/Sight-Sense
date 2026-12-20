import json
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from threading import Thread

import pytest

from src.ingestion.uploads import BASE_COLUMNS, CSV_COLUMNS, UploadError, parse_upload, save_upload
from src.server import DIST, api, handler

CSV = (BASE_COLUMNS + """
scrim,1,1,Ascent,13.05,Blue,defender,Alex,Jett,2026-01-01T10:00:00Z,holder,Vandal,0,50
scrim,1,1,Ascent,13.05,Blue,defender,Alex,Jett,2026-01-01T10:00:01Z,opening_kill,Vandal,,
scrim,1,2,Ascent,13.05,Blue,attacker,Alex,Jett,2026-01-01T10:02:00Z,cast,cloudburst,30,-40
scrim,2,1,Haven,11.00,Blue,attacker,Alex,Jett,2026-01-01T11:00:00Z,damage,Odin,,
""").encode()


def test_upload_rounds_preserves_scope_and_rejects_overwrite(tmp_path):
    assert (DIST.parent / 'public/rounds.csv').read_text().strip() == CSV_COLUMNS
    db = tmp_path / 'local.duckdb'
    sample = parse_upload(tmp_path, CSV)
    assert save_upload(db, sample) == dict(series_id='local-scrim', rounds=3, casts=1, weapons=3)
    catalog = json.loads(api(db, '/api/catalog', {}))
    assert {o['map'] for o in catalog['options']} == {'ascent', 'haven'}
    assert {(o['weapon'], o['map'], o['side']) for o in catalog['weaponOptions']} == {
        ('Vandal', 'ascent', 'defender'), ('Odin', 'haven', 'attacker')}
    params = dict(competition='Local rounds', team_id='local:Blue', map='ascent', side='defender', weapon='Vandal')
    data = json.loads(api(db, '/api/scout', params))
    assert len(data['weapons']) == 2 and data['profile'][0]['opening_kills'] == 1
    assert data['weapons'][0]['x'] == 0 and data['weapons'][1]['x'] is None
    page = api(db, '/api/report', dict(params, snapshot=data['snapshot'], view='weapons')).decode()
    assert 'Local CSV' in page and 'Licensed GRID' not in page
    with pytest.raises(UploadError, match='already exists'):
        save_upload(db, sample)
    assert json.loads(api(db, '/api/scout', params))['snapshot'] == data['snapshot']


@pytest.mark.parametrize('before,after', [
    (b'Vandal', b'unknown'), (b'0,50', b',50'), (b'0,50', b'inf,50'),
    (b'2026-01-01T10:00:00Z', b'bad'), (b'holder', b'purchase'),
    (b'defender', b'bad'), (b'scrim', b'../path'), (b'opening_kill', b'holder'),
])
def test_invalid_rows_fail_the_entire_import(tmp_path, before, after):
    with pytest.raises(UploadError, match='Line'):
        parse_upload(tmp_path, CSV.replace(before, after))


def test_grid_upload_needs_real_files_and_local_metadata(tmp_path):
    with pytest.raises(UploadError, match='ID'):
        parse_upload(tmp_path, CSV, '../1', '20')
    with pytest.raises(UploadError, match='metadata'):
        parse_upload(tmp_path, CSV, '1', '20')


def test_same_origin_upload_and_empty_library(tmp_path):
    path = tmp_path / 'new' / 'user.duckdb'
    with ThreadingHTTPServer(('127.0.0.1', 0), handler(path)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            def send(body, origin):
                client = HTTPConnection('127.0.0.1', server.server_port, timeout=15)
                client.request('POST', '/api/import', body, {'Origin': origin, 'Content-Type': 'application/octet-stream'})
                response = client.getresponse()
                response.read()
                client.close()
                return response.status

            local = f'http://127.0.0.1:{server.server_port}'
            assert send(CSV, 'https://other.invalid') == 403
            assert send(b'bad', local) == 400
            assert not path.exists()
            assert send(CSV, local) == 201
            assert send(CSV, local) == 400
        finally:
            server.shutdown()
            thread.join()


@pytest.mark.parametrize('index,weapon', [(1, 'Vandal'), (3, None)])
def test_single_round_with_only_one_kind_of_evidence(tmp_path, index, weapon):
    db = tmp_path / 'single.duckdb'
    content = CSV.splitlines()[0] + b'\n' + CSV.splitlines()[index]
    save_upload(db, parse_upload(tmp_path, content))
    results = json.loads(api(db, '/api/catalog', {}))
    assert len(results['options']) == 1
    assert bool(results['weaponOptions']) == bool(weapon)
    row = results['options'][0]
    params = {key: row[key] for key in ['competition', 'team_id', 'map', 'side']}
    scout = json.loads(api(db, '/api/scout', dict(params, weapon=weapon or 'Operator')))
    assert len(scout['weapons']) == int(bool(weapon))
    assert len(scout['casts']) == int(not weapon)


def test_cast_landing_is_scoped_to_one_event_in_an_existing_library(tmp_path):
    db = tmp_path / 'local.duckdb'
    save_upload(db, parse_upload(tmp_path, CSV))
    params = dict(competition='Local rounds', team_id='local:Blue', map='ascent', side='attacker')
    original = json.loads(api(db, '/api/scout', params))['casts'][0]
    assert 'landing_x_cm' not in original
    row = CSV.splitlines()[3].replace(b'scrim', b'practice')
    content = CSV_COLUMNS.encode() + b'\n' + row + b',0,-4200\n' + row.replace(b'02:00Z', b'02:05Z') + b',,'
    save_upload(db, parse_upload(tmp_path, content))
    data = json.loads(api(db, '/api/scout', params))
    assert data['counts']['located'] == 3
    landed = [e for e in data['casts'] if e['landing_x_cm'] is not None]
    assert len(landed) == 1
    cast = landed[0]
    assert (cast['series_id'], cast['event_id']) == ('local-practice', 'row-2')
    assert (cast['x'], cast['y'], cast['landing_x_cm'], cast['landing_y_cm']) == (30, -40, 0, -4200)
    assert json.loads(api(db, '/api/scout', dict(params, series_id='local-scrim')))['casts'] == [original]


@pytest.mark.parametrize('index,coords', [(3,b',10'), (3,b'0,'), (3,b'nan,1'), (3,b'0,inf'), (1,b'0,20')])
def test_invalid_landing_rejects_upload(tmp_path, index, coords):
    with pytest.raises(UploadError, match='Line 2'):
        parse_upload(tmp_path, CSV_COLUMNS.encode() + b'\n' + CSV.splitlines()[index] + b',' + coords)
