"""Offline brief graphics using the dashboard's versioned map configuration."""

import base64
import json

import math
from pathlib import Path

import pandas as pd

from src.analytics.patterns import Finding

_WEB = Path(__file__).resolve().parents[2] / 'web'
_ARENAS = json.loads((_WEB / 'src/arenas.json').read_text(encoding='utf-8'))


def cells(events: pd.DataFrame, size: int) -> pd.DataFrame:
    points = events.dropna(subset=['x', 'y'])[['x', 'y']]
    return ((points // size) * size).groupby(['x', 'y']).size().reset_index(name='count')


def region_svg(events: pd.DataFrame, finding: Finding) -> str:
    size = finding.cell_cm
    grid = cells(events, size)
    left, top = grid.x.min(), grid.y.max()
    width, height = (grid.x.max() - left) / size + 1, (top - grid.y.min()) / size + 1
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" height="220" width="100%">']
    peak = grid['count'].max()
    for x, y, count in grid.itertuples(index=False):
        stroke = '#f59022' if (x, y) == (finding.x0, finding.y0) else 'none'
        svg.append(f'<g transform="translate({(x-left)/size} {(top-y)/size})">'
                   f'<rect x=".04" y=".04" width=".92" height=".92" fill="#13776d" '
                   f'fill-opacity="{math.sqrt(count / peak)}" stroke="{stroke}" stroke-width=".08"/>'
                   f'<text x=".5" y=".65" text-anchor="middle" font-size=".44" fill="white">{count}</text></g>')
    return ''.join(svg) + '</svg>'

def map_svg(events: pd.DataFrame, finding: Finding) -> str | None:
    """Embed the full local map so downloaded reports work offline."""
    name = str(events['map'].iat[0]).lower()
    arena = _ARENAS.get(name)
    patch = events.version.iat[0]
    if not arena or patch not in arena['patches'] or not events.version.eq(patch).all():
        return None
    asset = _WEB / 'public/scouting' / f"{name}-{patch.replace('.', '')}.png"
    if not asset.is_file():
        return None

    def orient(u: float, v: float) -> tuple[float, float]:
        if arena['rotate'] == -90:
            return v, 512-u
        return (512-v, u) if arena['rotate'] == 90 else (u, v)

    def project(x: float, y: float) -> tuple[float, float]:
        return orient(512*(arena['offsetX'] + y*arena['scale']), 512*(arena['offsetY'] - x*arena['scale']))

    coords = [project(x, y) for x, y in events[['x', 'y']].dropna().itertuples(index=False)]
    if not all(0 <= x <= 512 and 0 <= y <= 512 for x, y in coords):
        return None
    encoded = base64.b64encode(asset.read_bytes()).decode('ascii')
    angle = arena['rotate']
    svg = ['<svg viewBox="-12 -12 536 536" role="img" aria-label="Caster positions with defense at the top">',
           f'<image width="512" height="512" transform="rotate({angle} 256 256)" '
           f'href="data:image/png;base64,{encoded}"/>']
    for label, site in zip('ABC', arena['sites']):
        x, y = orient(*site)
        svg.append(f'<text x="{x}" y="{y+7}" text-anchor="middle" stroke="#101220" stroke-width="4" '
                   f'paint-order="stroke" font-weight="bold" font-size="21" fill="white">{label}</text>')
    for x, y in coords:
        svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" fill="#56ffdf" stroke="#101220"/>')
    half = finding.cell_cm / 2
    x, y = project(finding.x0 + half, finding.y0 + half)
    size = 512 * arena['scale'] * finding.cell_cm
    svg.append(f'<rect x="{x-size/2}" y="{y-size/2}" width="{size}" height="{size}" '
               'fill="none" stroke="#ffbf55" stroke-width="3"/></svg>')
    return ''.join(svg)
