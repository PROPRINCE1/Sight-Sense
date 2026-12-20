"""HTTP boundary for the local dashboard and its hosted API."""

import base64
import gzip
import hmac
import os
import json
import mimetypes
from dataclasses import asdict, fields, replace
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlsplit

import duckdb
import pandas as pd

from src.analytics.patterns import Finding, detect
from src.analytics.utility import breakdown, category, priority
from src.database.queries import METHOD, Filters, Scout, audits, catalog, explore, totals, weapon_catalog
from src.database.schema import revision
from src.ingestion.sample import PROJECT
from src.ingestion.uploads import MAX_UPLOAD, UploadError, parse_upload, save_upload
from src.intelligence.evidence import REFS, period, report, response

DIST = PROJECT / 'web' / 'dist'
SELF = {'Cloud9', 'Cloud9 GC'}


def encode(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()


def rows(frame: pd.DataFrame) -> list[dict]:
    return json.loads(frame.to_json(orient='records', date_format='iso', double_precision=15))


def signal(f: Finding, own: bool) -> dict:
    return {**{field: getattr(f, field) for field in ('id', 'agent', 'player_name', 'ability', 'x0', 'y0',
                                                      'hits', 'eligible', 'series', 'excluded', 'status', 'comparison')},
            'type': category(f.ability), 'response': response(f, own),
            'refs': list(zip(f.events.series_id, f.events.session, f.events.event_id))}


def parse(params: dict[str, str]) -> tuple[Filters, int, int]:
    values = {field.name: params[field.name] for field in fields(Filters) if params.get(field.name)}
    if not {'team_id', 'competition', 'side', 'map'} <= values.keys():
        raise ValueError('Select a competition, team, map and side.')
    if 'round_no' in values:
        values['round_no'] = int(values['round_no'])
    size, minimum = int(params.get('size', 500)), int(params.get('minimum', 2))
    if size not in (250, 500, 750, 1000) or not 2 <= minimum <= 10:
        raise ValueError('Invalid pattern thresholds')
    return Filters(**values), size, minimum


@lru_cache(maxsize=24)
def analyze(path: Path, snapshot: str, method: str, scope: Filters, size: int, minimum: int) -> tuple[Scout, list, bytes]:
    with duckdb.connect(path, read_only=True) as db:
        if revision(db) != snapshot:
            raise ValueError('Dataset changed. Refresh the scouting view.')
        scout = explore(db, scope)
        alternate = 'attacker' if scope.side == 'defender' else 'defender'
        other = totals(db, replace(scope, side=alternate))
        audit = rows(audits(db, scope))
    for item in audit:
        item['audit'] = json.loads(item['audit'])
    findings = detect(scout.rounds, scout.casts, size, minimum)
    own = not scout.rounds.empty and scout.rounds.team_name.iloc[0] in SELF
    keys = [*REFS, 'agent', 'x', 'y', 'player_id', 'feed_line', 'envelope_id', 'version']
    cast_keys = keys + ['ability', 'quality', 'supplement_line']
    if 'landing_x_cm' in scout.casts and scout.casts.landing_x_cm.notna().any():
        cast_keys.extend(['landing_x_cm', 'landing_y_cm'])
    payload = encode({'period': period(scout), 'counts': asdict(scout.counts), 'other': asdict(other),
                      'audit': audit, 'snapshot': snapshot, 'profile': rows(scout.profile),
                      'usage': rows(breakdown(scout.casts)),
                      'findings': [signal(f, own) for f in findings],
                      'weapons': rows(scout.weapons[keys + ['action', 'weapon']]),
                      'casts': rows(scout.casts[cast_keys])})
    return scout, findings, payload


@lru_cache(maxsize=2)
def catalog_payload(path: Path, snapshot: str) -> bytes:
    with duckdb.connect(path, read_only=True) as db:
        if revision(db) != snapshot:
            raise ValueError('Dataset changed. Refresh the scouting view.')
        options = catalog(db)
        weapons = weapon_catalog(db)
        synthetic = db.execute("SELECT count(*) FROM matches WHERE json_extract_string(audit, '$.synthetic')='true'").fetchone()[0]
    options['own'] = options.team_name.isin(SELF)
    weapons['own'] = weapons.team_name.isin(SELF)
    weapons['weapon'] = weapons.weapon.str.title()
    abilities = sorted(options.ability.dropna().unique(), key=lambda a: (priority(a), a))
    metadata = encode({'abilities': {a: category(a) for a in abilities}, 'synthetic': bool(synthetic)})
    # Reuse the serialized records directly. Decoding the whole catalog into Python
    # dictionaries only to encode it again dominates larger imports.
    records = options.to_json(orient='records', date_format='iso', force_ascii=False).encode()
    coverage = weapons.to_json(orient='records', date_format='iso', force_ascii=False).encode()
    return metadata[:-1] + b',"options":' + records + b',"weaponOptions":' + coverage + b'}'


def api(path: Path, route: str, params: dict[str, str]) -> bytes:
    if not path.is_file():
        if route == '/api/catalog':
            return encode({'options': [], 'abilities': {}, 'weaponOptions': []})
        raise ValueError('Import a GRID series first.')
    with duckdb.connect(path, read_only=True) as db:
        snapshot = revision(db)
        if route == '/api/catalog':
            return catalog_payload(path, snapshot)
        scope, size, minimum = parse(params)
        # Keep the read handle open across the cached query to avoid reopening
        # the entire DuckDB file on each cold selection.
        scout, findings, payload = analyze(path, snapshot, METHOD, scope, size, minimum)
    if route == '/api/scout':
        return payload
    if params.get('snapshot') != snapshot or scout.rounds.empty:
        raise ValueError('No matching snapshot. Refresh the scouting view.')
    selected = next((f for f in findings if f.id == params.get('finding')), None)
    if selected is None and (findings or params.get('finding')):
        raise ValueError('Finding is not in the filtered evidence.')
    synthetic = any(row['audit'].get('synthetic') for row in json.loads(payload)['audit'])
    return report(scout, selected, synthetic, scout.rounds.team_name.iloc[0] in SELF,
                  weapons_first=params.get('view') == 'weapons').encode()


def handler(database: Path, *, practice: bool = False) -> type[BaseHTTPRequestHandler]:
    database_lock = Lock()
    importing = Lock()

    domain = '' if practice else os.getenv('RAILWAY_PUBLIC_DOMAIN', '').strip().lower()
    password = os.getenv('SIGHT_SENSE_PASSWORD', '')
    credentials = b'Basic ' + base64.b64encode(f'scout:{password}'.encode())

    class LocalHandler(BaseHTTPRequestHandler):
        def valid_host(self) -> bool:
            host = self.headers.get('Host', '').lower()
            if domain:
                return host in {domain, f'{domain}:443'}
            return host.partition(':')[0] in {'127.0.0.1', 'localhost'}

        def authorized(self) -> bool:
            if not domain:
                return True
            if not password:
                # A fresh installation can display an empty library before setup.
                if self.command == 'GET' and urlsplit(self.path).path == '/api/catalog' and not database.exists():
                    return True
                self.send_error(503, 'Set SIGHT_SENSE_PASSWORD on Railway to enable the library.')
                return False
            if hmac.compare_digest(self.headers.get('Authorization', '').encode(), credentials):
                return True
            self.send_response(401)
            self.send_header('WWW-Authenticate', 'Basic realm="Sight Sense", charset="UTF-8"')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return False

        def log_request(self, code='-', size='-'):
            pass  # Do not write licensed filter values to logs.

        def not_found(self, route: str) -> None:
            # Chrome probes for optional workspace configuration when DevTools opens.
            if self.command != 'GET' or route != '/.well-known/appspecific/com.chrome.devtools.json':
                self.log_error('404 Not Found: %s %s', self.command, route)
            self.send_response(404)
            self.send_header('Content-Length', '0')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()

        def do_POST(self) -> None:
            if practice:
                return self.send_error(403, 'Practice data is read-only.')
            url = urlsplit(self.path)
            if url.path != '/api/import':
                return self.not_found(url.path)
            host = self.headers.get('Host')
            port = self.server.server_port
            origin = self.headers.get('Origin', '')
            if domain:
                # The browser talks to its own origin through the Vercel rewrite.
                # Cross-origin scripts cannot send this header without CORS preflight.
                trusted = (self.valid_host() and origin.startswith('https://')
                           and self.headers.get('X-Sight-Sense-Upload') == '1'
                           and self.headers.get('Sec-Fetch-Site', 'same-origin') == 'same-origin')
            else:
                trusted = host in {f'localhost:{port}', f'127.0.0.1:{port}'} and origin == f'http://{host}'
            if not trusted or self.headers.get('Content-Type') != 'application/octet-stream':
                return self.send_error(403)
            if not self.authorized():
                return
            if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length', [])) != 1:
                return self.send_error(411)
            if not importing.acquire(blocking=False):
                return self.send_error(409, 'An import is already running.')
            try:
                size = int(self.headers['Content-Length'])
                if not 0 < size <= MAX_UPLOAD:
                    raise UploadError('Choose a nonempty file up to 24 MB.')
                params = parse_qs(url.query, max_num_fields=2)
                self.connection.settimeout(30)
                content = self.rfile.read(size)
                if len(content) != size:
                    raise UploadError('Upload interrupted. Try again.')
                root = database.resolve().parent
                if root.is_relative_to(PROJECT):
                    raise UploadError('Configure a data directory outside the project before importing.')
                root.mkdir(parents=True, exist_ok=True)
                sample = parse_upload(root, content, params.get('series', [''])[0], params.get('feed_bytes', [''])[0])
                with database_lock:
                    result = save_upload(database, sample)
                status = 201
            except UploadError as error:
                status, result = 400, {'error': str(error)}
            except (ValueError, OSError, duckdb.Error):
                status, result = 400, {'error': 'Unable to import. Check the file and local database access.'}
            finally:
                importing.release()
            payload = encode(result)
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self) -> None:
            url = urlsplit(self.path)
            if url.path == '/api/health':
                payload = encode({'ok': True})
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Cache-Control', 'no-store')
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return
            if not self.valid_host():
                return self.send_error(403)
            route = '/favicon.svg' if url.path == '/favicon.ico' else url.path
            if route in {'/api/catalog', '/api/scout', '/api/report'}:
                if not self.authorized():
                    return
                try:
                    params = {k: v[0] for k, v in parse_qs(url.query, max_num_fields=24).items()}
                    with database_lock:
                        content = api(database, route, params)
                except (ValueError, duckdb.Error) as error:
                    self.log_error('%s', error)
                    return self.send_error(400, 'Unable to load this selection. Check the local import.')
                mime = 'text/html' if route == '/api/report' else 'application/json'
            else:
                file = DIST / ('index.html' if route == '/' else route.lstrip('/'))
                if not file.resolve().is_relative_to(DIST) or not file.is_file():
                    return self.not_found(route)
                content = file.read_bytes()
                mime = 'text/javascript' if file.suffix == '.js' else mimetypes.guess_file_type(file)[0]
            compress = (mime == 'application/json' and len(content) > 4096 and
                        'gzip' in (item.strip() for item in self.headers.get('Accept-Encoding', '').split(',')))
            if compress:
                content = gzip.compress(content, compresslevel=1)
            self.send_response(200)
            if compress:
                self.send_header('Content-Encoding', 'gzip')
                self.send_header('Vary', 'Accept-Encoding')
            self.send_header('Content-Type', mime or 'application/octet-stream')
            self.send_header('Content-Length', str(len(content)))
            cache = 'no-store'
            if route.startswith('/assets/'):
                cache = 'public,max-age=31536000,immutable'
            elif route.startswith('/scouting/') and route.endswith('.png'):
                cache = 'private,max-age=3600'
            self.send_header('Cache-Control', cache)
            self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
            if route == '/api/report':
                self.send_header('Content-Disposition', 'attachment; filename="sight-sense-brief.html"')
            self.end_headers()
            try:
                self.wfile.write(content)
            except ConnectionError:
                pass  # The browser cancelled a previous selection.

    return LocalHandler


def serve(database: Path, port: int, host: str = '127.0.0.1', *, practice: bool = False) -> None:
    if not (DIST / 'index.html').exists():
        raise SystemExit('Build the dashboard first: inside web, run npm ci then npm run build')
    with ThreadingHTTPServer((host, port), handler(database, practice=practice)) as server:
        print(f'Sight Sense: http://{host}:{port}', flush=True)
        server.serve_forever()
