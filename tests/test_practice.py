import json

import pytest

from src.demo import create_practice_library
from src.server import api


def test_practice_library_supports_the_local_walkthrough(tmp_path):
    database = tmp_path / 'practice.duckdb'
    create_practice_library(database)
    with pytest.raises(FileExistsError):
        create_practice_library(database)
    catalog = json.loads(api(database, '/api/catalog', {}))
    assert catalog['synthetic']
    assert len({row['series_id'] for row in catalog['options']}) == 4
    assert {row['weapon'] for row in catalog['weaponOptions']} == {'Operator', 'Odin'}
    for arena in ['Ascent', 'Haven']:
        params = dict(team_id='north', map=arena, side='defender', competition='Practice league')
        data = json.loads(api(database, '/api/scout', params))
        assert data['weapons'] and data['findings']
        lead = data['findings'][0]
        page = api(database, '/api/report', dict(params, snapshot=data['snapshot'], finding=lead['id']))
        assert b'Synthetic practice data' in page and b'data:image/png;base64,' in page
        if arena == 'Ascent':
            assert (lead['hits'], lead['eligible']) == (26, 40)
